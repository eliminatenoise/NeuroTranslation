"""Select a horizon-trained movement filter and a recurrent attention checkpoint on development data."""
import argparse
import time
import numpy as np
import torch
from safetensors.torch import save_file,load_file
from data import HERE,STUDY,SEED,prepare,unit_weights,read,write,sha,summaries
from network import MovementPath,primitives,linear,planes

SOURCES={"way":[0],"cmu":[1],"pooled":[0,1]}


def weighted_ridge(sets,which,penalty):
    coeff=np.empty((2,3,8),dtype="f4")
    for kind in range(2):
        for h in range(3):
            gram=np.zeros((8,8));cross=np.zeros(8);fits=0
            for k in which:
                d=sets[k];sel=(d["limb"]//2==kind)&np.isfinite(d["y"][:,h]).all(1)
                if not sel.any():continue
                x=d["x"][sel].astype(float);y=d["y"][sel,h].astype(float)
                w=d["w"][sel].copy();w/=w.sum()
                s=w@np.square(y).sum(1);w/=max(s,1e-9)
                gram+=np.einsum("n,nid,njd->ij",w,x,x,optimize=True)
                cross+=np.einsum("n,nid,nd->i",w,x,y,optimize=True);fits+=1
            if fits:
                reg=penalty*max(np.trace(gram)/8,1e-8)
                coeff[kind,h]=np.linalg.solve(gram+reg*np.eye(8),cross)
            else:coeff[kind,h]=coeff[0,h]
    return coeff


def tensors(d):
    return torch.from_numpy(d["x"]),torch.from_numpy(d["limb"])


@torch.inference_mode()
def apply(model,d):
    x,j=tensors(d);model.eval()
    return torch.cat([model(v,k) for v,k in zip(x.split(768),j.split(768))]).numpy()


def risk(d,p):
    y=d["y"];norm=np.linalg.norm(y,axis=2)
    error=np.linalg.norm(y-p,axis=2)
    values=[]
    for h in range(3):
        valid=np.isfinite(norm[:,h]);w=d["w"][valid]
        values.append(float(np.dot(w,error[valid,h])/max(1e-10,np.dot(w,norm[valid,h]))))
    return float(np.mean(values))


def train(name,threads):
    torch.set_num_threads(threads);torch.set_num_interop_threads(1);torch.manual_seed(SEED)
    rng=np.random.default_rng(SEED);augmentation=np.random.default_rng(SEED+47)
    sets=prepare("fit");dev=prepare("tune")
    for d in [*sets,*dev]:d["w"]=unit_weights(d)
    which=SOURCES[name]
    grids=[]
    for penalty in (.0001,.01,.1,1.):
        c=weighted_ridge(sets,which,penalty)
        losses=[risk(d,linear(d["x"],d["limb"],c)) for d in dev]
        grids.append((float(np.mean([losses[k] for k in which])),penalty,c,losses))
    _,penalty,coef,_=min(grids,key=lambda row:row[0])
    net=MovementPath(coef);old={k:v.detach().clone() for k,v in net.named_parameters()}
    opt=torch.optim.AdamW(net.parameters(),lr=.00065,weight_decay=.005)
    # A development probe spans each group; the complete development set chooses the route after training.
    probe=[]
    for d in dev:
        take=np.arange(0,len(d["x"]),max(1,len(d["x"])//1400))
        v={k:arr[take] for k,arr in d.items() if isinstance(arr,np.ndarray)}
        v["w"]=unit_weights(v);probe.append(v)
    sources=[]
    for i in which:
        d=sets[i];valid=np.isfinite(d["y"]).all((1,2));ids=np.flatnonzero(valid)
        weight=d["w"][ids];weight=weight/weight.sum()
        norm=np.linalg.norm(d["y"][ids],axis=2).mean(1)
        sources.append((i,ids,weight,float(weight@norm)))
    best=float("inf");best_epoch=0;curve=[];started=time.monotonic()
    for epoch in range(1,49):
        net.train();train_losses=[]
        for _ in range(48):
            xrows=[];yrows=[];krows=[];scales=[]
            for i,ids,weight,unit in sources:
                chosen=rng.choice(ids,128//len(sources),p=weight)
                d=sets[i];x=torch.from_numpy(d["x"][chosen]);y=torch.from_numpy(d["y"][chosen])
                if i==1:
                    count=len(chosen)//2
                    x[:count],y[:count]=planes(x[:count],y[:count],augmentation)
                xrows.append(x);yrows.append(y);krows.append(torch.from_numpy(d["limb"][chosen]))
                scales.append(torch.full((len(chosen),1),max(unit,1e-5)))
            p=net(torch.cat(xrows),torch.cat(krows))
            diff=(p-torch.cat(yrows))/torch.cat(scales)[:,:,None]
            error=(diff.square().sum(2)+1e-7).sqrt().mean()
            opt.zero_grad(set_to_none=True);error.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.3);opt.step()
            train_losses.append(float(error.detach()))
        val=[risk(probe[i],apply(net,probe[i])) for i in which]
        criterion=float(np.mean(val));curve.append({"epoch":epoch,"training":float(np.mean(train_losses)),"development":val})
        if criterion<best-1e-6:
            best=criterion;best_epoch=epoch;save_file(net.state_dict(),str(HERE/(name+".safetensors")))
        if epoch-best_epoch>=8:break
    net.load_state_dict(load_file(str(HERE/(name+".safetensors"))))
    held=[risk(d,apply(net,d)) for d in dev]
    write(HERE/(name+"-fit.json"),{"protocol":sha(STUDY/"PROTOCOL.json"),"architecture":sha(STUDY/"network.py"),"fitting":sha(STUDY/"fit.py"),
        "weights":sha(HERE/(name+".safetensors")),"penalty":penalty,"grid":[[p,s] for _,p,c,s in grids],"full_development":held,
        "best_epoch":best_epoch,"epochs":len(curve),"plateau":len(curve)-best_epoch>=8,"curve":curve,
        "seconds":time.monotonic()-started,"threads":threads,"parameters":sum(p.numel() for p in net.parameters()),
        "changed_tensors":sum(not torch.equal(v.detach(),old[k]) for k,v in net.named_parameters()),
        "fit_rows_per_source":[len(sets[i]["x"]) for i in which]})
    print(name,best_epoch,len(curve),held,flush=True)


def open_model(name):
    meta=read(HERE/(name+"-fit.json"));p=HERE/(name+".safetensors")
    assert sha(p)==meta["weights"]
    state=load_file(str(p));model=MovementPath(state["ridge"].numpy(),inherit=False)
    model.load_state_dict(state);model.eval()
    return model

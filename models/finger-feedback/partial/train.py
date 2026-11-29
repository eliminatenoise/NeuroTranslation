"""Fit and select 300 ms camera forecasts on the training and development people."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import file_digest
import argparse
import copy
import json
import os
import time
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import save_file
from partial_model import PARENT, METHODS, initialize, causal_fill, linear_features, linear_predictions
from visibility import CONDITIONS, assigned, configurations
from study_data import dataset

SEED = 29112026
PENALTIES = (.0001,.001,.01,.1)

def digest(file):
    with Path(file).open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def read_split(directory, split):
    rows = dataset(directory,split)
    usable = rows["mask"][:,0] & rows["guard"]
    return (torch.from_numpy(rows["x"][usable,:,:15].copy()), torch.from_numpy(rows["y"][usable,:15].copy()),
            rows["key"][usable])

def group_mean(error, keys, pattern):
    means=[]
    for person in np.unique(keys[:,1]):
        groups = [error[(keys[:,1]==person)&(pattern==k)] for k in range(len(CONDITIONS))]
        if any(len(a)==0 for a in groups):
            raise ValueError("Each development participant needs examples of every missing-input pattern.")
        means.append(np.mean([np.mean(a,dtype=np.float64) for a in groups]))
    return float(np.mean(means))

def errors(pred, target, mask):
    return ((pred-target).abs()*mask).sum(1)/mask.sum(1).clamp_min(1)

def loss(pred, target, mask):
    distance = F.smooth_l1_loss(pred/25,target/25,reduction="none",beta=.4)
    seen = (distance*mask).sum(1)/mask.sum(1).clamp_min(1)
    unseen = (distance*(~mask)).sum(1)/(~mask).sum(1).clamp_min(1)
    return (.85*seen+.15*unseen).mean()

def ridge_statistics(data, masks, prior):
    q,y,keys=data
    patterns,digits=assigned(keys)
    visible=masks[patterns,digits]
    ncol=16
    pieces=[(np.zeros((15,ncol+1,ncol+1)),np.zeros((15,ncol+1))),
            (np.zeros((15*ncol+1,15*ncol+1)),np.zeros((15*ncol+1,15)))]
    sizes=dict(zip(*np.unique(keys[:,1],return_counts=True)))
    for start in range(0,len(q),512):
        idx=slice(start,start+512);mask=visible[idx]
        filled=causal_fill(q[idx],mask,prior)
        f=linear_features(filled,mask,prior).numpy().astype(np.float64)
        base=np.ones((len(f),15,1));x=np.concatenate((base,f),axis=2)
        cross=np.column_stack((np.ones(len(f)),f.reshape(len(f),-1)))
        target=(y[idx].numpy()-filled[:,-1].numpy()).astype(np.float64)/25
        weights=np.sqrt([1/(len(sizes)*sizes[p]) for p in keys[idx,1]])
        x=x*weights[:,None,None];cross=cross*weights[:,None];target=target*weights[:,None]
        by_joint=x.transpose(1,0,2)
        pieces[0][0][:]+=by_joint.transpose(0,2,1)@by_joint
        pieces[0][1][:]+=(by_joint.transpose(0,2,1)@target.T[:,:,None]).squeeze(2)
        pieces[1][0][:]+=cross.T@cross;pieces[1][1][:]+=cross.T@target
    return pieces

def solve(piece, penalty):
    g,b=piece
    r=np.eye(g.shape[-1]);r[0,0]=1.e-8
    if g.ndim==3:
        c=np.linalg.solve(g+penalty*r,b[:,:,None])[:,:,0]
    else:
        c=np.linalg.solve(g+penalty*r,b)
    return torch.from_numpy(c.astype(np.float32))

@torch.inference_mode()
def evaluate(model, data, masks, coefficients=None):
    q,y,keys=data;pattern,digits=assigned(keys);output=[]
    for start in range(0,len(q),384):
        end=start+384;qq=q[start:end];m=masks[pattern[start:end],digits[start:end]]
        if coefficients is None:
            output.append(model(qq,m))
        else:
            filled=causal_fill(qq,m,model.core.prior[:15])
            f=linear_features(filled,m,model.core.prior[:15])
            a,b=linear_predictions(filled,f,*coefficients)
            output.append(torch.stack((filled[:,-1],a,b),dim=1))
    return torch.cat(output),masks[pattern,digits][:,-1],pattern

def fit(directory, output, threads):
    if output.exists():
        raise ValueError("Choose a new output directory for this fit.")
    torch.set_num_threads(threads);torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest");torch.manual_seed(SEED)
    rng=np.random.default_rng(SEED)
    loops=json.loads((PARENT/"model.json").read_text())["loops"]
    model=initialize(loops);masks=torch.from_numpy(configurations())
    fitting=read_split(directory,"fit");dev=read_split(directory,"development")
    if set(fitting[2][:,1])&set(dev[2][:,1]):raise ValueError("Fitting and development people overlap.")
    q,y,keys=fitting
    train_groups=[np.flatnonzero(keys[:,1]==p) for p in np.unique(keys[:,1])]
    dev_keys=dev[2]
    select=np.sort(np.concatenate([rng.choice(np.flatnonzero(dev_keys[:,1]==p),min(640,int(np.sum(dev_keys[:,1]==p))),replace=False) for p in np.unique(dev_keys[:,1])]))
    check=(dev[0][select],dev[1][select],dev_keys[select])
    equations=ridge_statistics(fitting,masks,model.core.prior[:15]);rank=[]
    for penalty in PENALTIES:
        pair=tuple(solve(g,penalty) for g in equations)
        linear,visible,pattern=evaluate(model,dev,masks,pair)
        rank.append([group_mean(errors(linear[:,j],dev[1],visible).numpy(),dev_keys,pattern) for j in (1,2)])
    best_penalties=[PENALTIES[i] for i in np.argmin(rank,axis=0)]
    coef=tuple(solve(g,s) for g,s in zip(equations,best_penalties))
    score=lambda v,m,pat,d:group_mean(errors(v,d[1],m).numpy(),d[2],pat)
    initial,vis,patterns=evaluate(model,check,masks)
    best=score(initial,vis,patterns,check);best_step=0
    best_weights=copy.deepcopy(model.state_dict());history=[{"step":0,"development_degrees":best}]
    step=0;started=time.monotonic()
    for lr in (2.e-4,7.e-5,2.e-5):
        model.load_state_dict(best_weights)
        optimizer=torch.optim.AdamW(model.parameters(),lr=lr,weight_decay=.001)
        stale=0
        while stale<4:
            for _ in range(100):
                idx=np.concatenate([rng.choice(g,8) for g in train_groups]);rng.shuffle(idx)
                mask=masks[rng.integers(0,len(CONDITIONS),len(idx)),rng.integers(0,5,len(idx))]
                optimizer.zero_grad(set_to_none=True)
                out=model(q[idx],mask);cost=loss(out,y[idx],mask[:,-1]);cost.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),2.);optimizer.step();step+=1
            out,vis,patterns=evaluate(model,check,masks);current=score(out,vis,patterns,check)
            history.append({"step":step,"rate":lr,"development_degrees":current})
            print(f"Update {step}: validation error {current:.4f} degrees",flush=True)
            if current<best-.01:
                best=current;best_step=step;best_weights=copy.deepcopy(model.state_dict());stale=0
            else:stale+=1
    model.load_state_dict(best_weights);model.eval()
    linear,visible,patterns=evaluate(model,dev,masks,coef)
    net,_,_=evaluate(model,dev,masks);pred=torch.cat((linear,net[:,None,:]),dim=1)
    options=[]
    for counts in product(range(5),repeat=len(METHODS)):
        if sum(counts)!=4:continue
        weights=torch.tensor(counts,dtype=torch.float32)/4
        err=score((pred*weights[None,:,None]).sum(1),visible,patterns,dev)
        options.append((err,sum(n>0 for n in counts),sum(i*n for i,n in enumerate(counts)),counts))
    winning=min(options);grid=[{"weights":[n/4 for n in c],"degrees":v} for v,_,_,c in options]
    output.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        dest=Path(tmp)/"checkpoint";dest.mkdir()
        save_file(best_weights,str(dest/"masked.safetensors"))
        np.savez(dest/"linear.npz",joint=coef[0].numpy(),cross=coef[1].numpy(),prior=model.core.prior[:15].numpy())
        spec={"version":1,"horizon_ms":300,"spacing_ms":50,"frames":8,"angles":15,"loops":loops,"methods":list(METHODS),
              "weights":[n/4 for n in winning[3]],"finger_model_sha256":digest(PARENT/"attention.safetensors"),
              "masked_sha256":digest(dest/"masked.safetensors"),"linear_sha256":digest(dest/"linear.npz"),
              "trainable_parameters":sum(p.numel() for p in model.parameters() if p.requires_grad)}
        report={"seed":SEED,"prepared_data_sha256":digest(directory/"recordings.json"),"fit_people":sorted(map(int,np.unique(keys[:,1]))),
                "development_people":sorted(map(int,np.unique(dev_keys[:,1]))),"fitting_windows":len(keys),"development_windows":len(dev_keys),
                "process_seconds_after_initial_validation":time.monotonic()-started,"best_update":best_step,"steps":step,"threads":threads,
                "ridge_penalties":list(PENALTIES),"ridge_development_degrees":rank,"selected_penalties":best_penalties,
                "transformer_validation":history,"development_mixtures":grid,"selected_development_degrees":winning[0]}
        for name,data in (("partial.json",spec),("fitting.json",report)):
            (dest/name).write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
        os.rename(dest,output)
    print("Selected",dict(zip(METHODS,spec["weights"])),winning[0],flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--threads",type=int,default=4)
    args=parser.parse_args()
    if args.threads<1:parser.error("Use at least one CPU thread.")
    fit(args.data,args.output,args.threads)

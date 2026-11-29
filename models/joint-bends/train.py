"""Fit an elbow and knee model using the downloadable Fitness training packets."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
from safetensors.torch import load_file, save_file
import torch
from torch.nn import functional as F

from bend import HERE, BendModel, physical


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def balanced(ids,valid):
    out=np.zeros(len(ids))
    chosen=ids[valid,:4]
    groups,inverse,frames=np.unique(chosen,axis=0,return_inverse=True,return_counts=True)
    mass=np.ones(len(groups))
    for depth in range(1,5):
        nodes,index=np.unique(groups[:,:depth],axis=0,return_inverse=True)
        if depth==1:
            mass/=len(nodes)
        else:
            _,parent,n=np.unique(nodes[:,:-1],axis=0,return_inverse=True,return_counts=True)
            mass/=n[parent.ravel()][index.ravel()]
    out[valid]=(mass/frames)[inverse.ravel()]
    return out


def packet(root,split,spec):
    manifest=json.loads((root/"packets.json").read_bytes())[split]
    items={"ids":[],"tokens":[],"controls":[],"y":[]}
    for file, fingerprint in manifest.items():
        p=root/split/file
        if digest(p)!=fingerprint:raise ValueError(f"Changed packet {p.name}")
        with np.load(p,allow_pickle=False) as f:
            for key in items:items[key].append(f[key])
    ids,x,b,y=(np.concatenate(items[k]) for k in ("ids","tokens","controls","y"))
    options=np.empty((len(ids),2,5),np.float32)
    for j in range(4):
        where=np.flatnonzero(ids[:,3]==j)
        for i in range(0,len(where),2048):
            ix=where[i:i+2048];options[ix]=physical(x[ix],b[ix],j,spec)
    w=balanced(ids,np.isfinite(y).all(1))
    return (torch.from_numpy(x),torch.from_numpy(options),torch.from_numpy(y)),w,ids


def criterion(ids,pred,y):
    delta=pred-y
    error=np.stack((abs(delta[:,0]),abs(delta[:,1]),abs(delta[:,1]-delta[:,0])),1)
    results=[]
    for family in (0,1):
        use=(ids[:,3]//2==family)&np.isfinite(y).all(1)
        weight=balanced(ids,use)
        results.append(np.average(error[use],axis=0,weights=weight[use]))
    return float(np.mean(results))


def fit_loss(output,target):
    return F.smooth_l1_loss(output/45,target/45,beta=.15)+.5*F.smooth_l1_loss(
        (output[:,1]-output[:,0])/45,(target[:,1]-target[:,0])/45,beta=.15)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packets",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--updates",type=int,default=3200)
    p.add_argument("--threads",type=int,default=4)
    p.add_argument("--mixture",choices=("observed","equal","extra"),default="equal")
    p.add_argument("--fresh",action="store_true",help="Start with new temporal weights.")
    p.add_argument("--keep-temporal-weights",action="store_true")
    a=p.parse_args()
    if a.updates<1 or a.threads<1 or a.output.exists():p.error("Choose a new output directory and positive updates and threads.")
    a.output.mkdir(parents=True)
    torch.set_num_threads(a.threads)
    torch.set_num_interop_threads(1)
    spec=json.loads((HERE/"MODEL.json").read_bytes())
    d,w,_=packet(a.packets,"fit",spec)
    s,sw,_=packet(a.packets,"synthetic",spec)
    v,_,ids=packet(a.packets,"development",spec)
    seed=spec["seed"]
    torch.manual_seed(seed)
    net=BendModel()
    if not a.fresh:
        net.load_state_dict(load_file(str(HERE/"starting.safetensors")))
    if a.keep_temporal_weights:
        net.blocks.requires_grad_(False);net.norm.requires_grad_(False)
    temporal=[*net.blocks.parameters(),*net.norm.parameters()]
    known={id(x) for x in temporal}
    groups=[{"params":[x for x in net.parameters() if x.requires_grad and id(x) not in known],"lr":.00065}]
    if not a.keep_temporal_weights:groups.append({"params":temporal,"lr":.00065 if a.fresh else .00022})
    optimizer=torch.optim.AdamW(groups,weight_decay=.001,foreach=False)
    best=reference=float("inf");stalls=0;history=[]
    for step in range(a.updates+1):
        if step:
            rng=np.random.default_rng(seed+step)
            ri=rng.choice(len(w),160,replace=True,p=w)
            si=rng.choice(len(sw),160,replace=True,p=sw)
            batch=[x[ri] for x in d]
            if a.mixture!="observed":
                n=80 if a.mixture=="equal" else 160
                batch=[torch.cat((x[ri[:n]],z[si[:n]])) for x,z in zip(d,s,strict=True)]
            optimizer.zero_grad(set_to_none=True)
            fit_loss(net(batch[0],batch[1]),batch[2]).backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            optimizer.step()
        if step%80 and step!=a.updates:continue
        with torch.inference_mode():
            pred=torch.cat([net(v[0][i:i+512],v[1][i:i+512]) for i in range(0,len(ids),512)]).numpy()
        value=criterion(ids,pred,v[2].numpy())
        history.append({"step":step,"development_deg":value})
        if value<best:
            best=value;save_file(net.state_dict(),str(a.output/"best.safetensors"))
        if best<reference*.997:
            reference,stalls=best,0
        else:stalls+=1
        if step>=480 and stalls>=6:break
    (a.output/"development.json").write_text(json.dumps(history,indent=2)+"\n")
    print(json.dumps({"updates":step,"best_development_deg":best}))


if __name__=="__main__":
    main()

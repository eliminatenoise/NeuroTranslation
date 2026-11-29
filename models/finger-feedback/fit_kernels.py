"""Model fitting and selection used for the released compact weights."""
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
from finger_model import FingerModel,MODES,objective
PRETRAIN=Path(__file__).resolve().parent/"initial-attention.safetensors"
NAMES=list(MODES)
SEED=2026112961
VARIANTS={'fresh': (False, False, True, 1), 'transfer': (True, False, True, 1), 'pooled': (True, True, True, 1), 'anonymous': (True, True, False, 1), 'recurrent': (True, True, True, 2)}

def configure(threads):
    torch.set_num_threads(threads);torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    if torch.cuda.is_available():torch.backends.cuda.matmul.allow_tf32=False
    torch.manual_seed(SEED)


def net(name,prior):
    transfer,_,ordered,loops=VARIANTS[name];torch.manual_seed(SEED)
    model=FingerModel(prior,loops,ordered)
    if transfer:
        src=load_file(str(PRETRAIN));s=model.state_dict()
        for k in s:
            if k.startswith(("blocks.","norm.")) or k=="times":
                if src[k].shape!=s[k].shape:raise ValueError(k)
                s[k]=src[k]
        model.load_state_dict(s)
    return model


def prior_for(fit):
    q=fit["x"][:,-1]; vals=[]
    for who in np.unique(fit["key"][:,1]):
        sel=(fit["key"][:,1]==who)&(q[:,43]>0)&(q[:,44]>0)
        vals.append(np.median(q[sel][:,[*range(15),17]],axis=0))
    return np.median(vals,axis=0).astype("f4")


def tensor(data,device):
    return {k:torch.from_numpy(np.asarray(data[k])).to(device) for k in ("x","y","mask")}


def agg(keys,mask,err):
    result=[]
    for who in np.unique(keys[:,1]):
        keep=keys[:,1]==who
        if not (mask[keep].any(0)).all():raise ValueError("Insufficient participant outcome")
        result.append([float(np.mean(err[keep,0][mask[keep,0]])),float(np.mean(err[keep,1][mask[keep,1]]))])
    return np.mean(result,axis=0).tolist()


@torch.no_grad()
def validation(model,arrays,dev):
    detail={}
    for mode in ("camera","band","all"):
        out=model(arrays["x"],torch.full((len(dev["key"]),),NAMES.index(mode),device=arrays["x"].device,dtype=torch.long))
        diff=(out-arrays["y"]).abs().cpu().numpy()
        errs=np.column_stack((diff[:,:15].mean(1),diff[:,15]))
        mask=dev["mask"].copy();mask[:,0]&=dev["guard"]
        detail[mode]=agg(dev["key"],mask,errs)
    # Pair the camera-only and electrical-only tasks and compare both outcomes when all sensors are available.
    v=detail
    score=(v["camera"][0]/25+v["band"][0]/25+v["all"][0]/25+v["camera"][1]/.5+v["band"][1]/.5+v["all"][1]/.5)/6.
    return score,detail


def groups(keys):
    return [np.flatnonzero((keys[:,:2]==pair).all(1)) for pair in np.unique(keys[:,:2],axis=0)]


def draw(group,n,rng):
    return np.array([v[rng.integers(len(v))] for v in (group[i] for i in rng.integers(len(group),size=n))])


def step(model,optimizer,a,b,modes,pooled):
    x=torch.cat((a["x"],b["x"]));y=torch.cat((a["y"],b["y"]))
    mask=b["mask"].clone();mask[:,0]=False
    if not pooled:mask[:]=False
    mask=torch.cat((a["mask"],mask))
    optimizer.zero_grad(set_to_none=True)
    loss=objective(model(x,modes),y,mask)
    if not torch.isfinite(loss):raise FloatingPointError("Nonfinite training objective")
    loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);optimizer.step()
    return loss

def balanced_rows(keys,per_group,seed):
    rng=np.random.default_rng(seed);out=[]
    for pair in np.unique(keys[:,:2],axis=0):
        idx=np.flatnonzero((keys[:,:2]==pair).all(1))
        out.extend(np.sort(rng.choice(idx,min(len(idx),per_group),replace=False)))
    return np.asarray(out,int)

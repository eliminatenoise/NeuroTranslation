"""Forecast and score on a recording clock using only readings available by issue time."""
from itertools import product
import numpy as np
import torch
from finger_model import MODES,anchor,clamp_forecast,ridge_forecast
NAMES=list(MODES)

@torch.no_grad()
def fixed(d,kind,mode,model,prior,coef=None,gain=0):
    outputs=[]
    for i in range(0,len(d["x"]),600):
        x=torch.from_numpy(d["x"][i:i+600]);m=torch.full((len(x),),NAMES.index(mode),dtype=torch.long)
        a=anchor(x,m,prior)
        if kind=="carry":y=a
        elif kind=="velocity":
            q=(x[:,-1,:15]-x[:,-3,:15]).clamp(-40,40)*3*MODES[mode][0]
            em=(x[:,-1,17]-x[:,-3,17]).clamp(-1.5,1.5)*3*MODES[mode][1]
            y=clamp_forecast(a+gain*torch.cat((q,em[:,None]),dim=1))
        elif kind=="ridge":y=ridge_forecast(x,m,prior,coef)
        else:y=model(x,m)
        outputs.append(y.numpy())
    return np.concatenate(outputs)


def summarise(d,p,include=None):
    delta=np.abs(d["y"]-p)
    if not np.isfinite(delta).all():raise ValueError("Nonfinite predictions")
    mask=d["mask"].copy()
    eligible=mask[:,0]&d["guard"]
    motion=np.abs(d["y"][:,:15]-d["x"][:,-1,:15]).mean(1)>5
    if include is None:include=np.ones(len(p),bool)
    people={}
    for who in np.unique(d["key"][:,1]):
        obs=(d["key"][:,1]==who)&include
        ang=obs&eligible;band=obs&mask[:,1];mv=ang&motion;allang=obs&mask[:,0]
        if not ang.any() or not band.any():raise ValueError((who,"No comparable measurements"))
        people[str(who)]={"angle":float(delta[ang,:15].mean(dtype=np.float64)),"band":float(delta[band,15].mean(dtype=np.float64)),
            "moving":float(delta[mv,:15].mean(dtype=np.float64)) if mv.any() else None,
            "angle_all":float(delta[allang,:15].mean(dtype=np.float64)),
            "each_joint":delta[ang,:15].mean(0,dtype=np.float64).tolist(),"counts":[int(obs.sum()),int(ang.sum()),int(band.sum()),int(mv.sum())]}
    return {"angle":float(np.mean([r["angle"] for r in people.values()])),"band":float(np.mean([r["band"] for r in people.values()])),
            "moving":float(np.mean([r["moving"] for r in people.values() if r["moving"] is not None])) if any(r["moving"] is not None for r in people.values()) else None,
            "angle_all":float(np.mean([r["angle_all"] for r in people.values()])),
            "counts":np.sum([r["counts"] for r in people.values()],axis=0).astype(int).tolist(),"people":people}

def directions(x,learned):
    q=x[:,:,:15]
    values=np.stack((q[:,-1]-q[:,-2],q[:,-2]-q[:,-3],(q[:,-3]-q[:,-5])*.5,
                    (q[:,-5]-q[:,0])/3.,learned[:,:15]-q[:,-1]),axis=-1)
    return np.clip(values.astype("f8")/25.,-3.,3.)


def run(d,learned,w0,initial_count,tau,personal=True):
    x=d["x"];keys=d["key"];features=directions(x,learned);out=learned.copy()
    q=x[:,-1,:15].astype("f8");eye=np.eye(5)[None]*initial_count
    changes=0;last=None;prev=0
    fixed_coeff=w0
    if not personal:
        out[:,:15]=np.clip(q+25.*np.einsum("njk,jk->nj",features,fixed_coeff),0,180)
        return out,0
    for i,k in enumerate(keys):
        ident=tuple(k[:3]);t=int(k[3])
        if ident!=last or t-prev!=4:
            a=np.broadcast_to(eye,(15,5,5)).copy();b=w0.copy()*initial_count;coefficient=w0
        elif i>=2 and np.array_equal(keys[i-2,:3],k[:3]) and keys[i-2,3]==t-8 and x[i,5,43]>0 and x[i-2,:,43].min()>0:
            v=features[i-2]
            y=np.clip((x[i,5,:15]-q[i-2])/25.,-4,4)
            decay=np.exp(-.20/tau)
            a=decay*(a-eye)+eye+v[:,:,None]*v[:,None,:]
            b=decay*(b-initial_count*w0)+initial_count*w0+v*y[:,None]
            coefficient=np.linalg.solve(a,b[:,:,None])[:,:,0];changes+=1
        out[i,:15]=np.clip(q[i]+25.*np.sum(features[i]*coefficient,axis=-1),0,180)
        last=ident;prev=t
    return out,changes

def paired(method,reference,metric):
    v=np.array([r[metric]-reference["people"][k][metric] for k,r in method["people"].items()
                if r[metric] is not None and reference["people"][k][metric] is not None])
    arr=np.asarray(list(product(range(len(v)),repeat=len(v)))) if len(v)<=5 else None
    return {"difference":float(v.mean()),"improved":int((v<0).sum()),"people":len(v),"resample_95":np.quantile(v[arr].mean(1),[.025,.975]).tolist()}

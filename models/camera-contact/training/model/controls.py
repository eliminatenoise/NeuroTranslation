"""Literal holds, damped changes and regularized linear controls for the same camera/sensor inputs."""
from collections import defaultdict
from itertools import combinations_with_replacement
import sys
import numpy as np
from contact import *
from train_contact import mean,grouped

GROUPS=[slice(0,5),slice(5,6),slice(6,12)]
def source_mean(err,k,records):
    by=defaultdict(list)
    for index in np.unique(k):by[records[index].meta['task']].append(mean(err[k==index],0))
    return mean(np.stack([mean(np.stack(v),0) for v in by.values()]),0)

def design(s,v,side):
    raw=v[:,:,:v.shape[2]//2]
    def reduce_vis(a):
        grid=a[:,:288].reshape(-1,3,2,4,2,6).mean((2,4)).reshape(len(a),-1)
        return np.column_stack([grid,a[:,288:]])
    return np.column_stack([np.ones(len(s)),side*2-1,s[:,-1,:27],s[:,-1,54:81],s[:,-3:,54:81].mean(1),s[:,0,27:54],s[:,:,81:].mean(1),
        reduce_vis(raw[:,-1]),reduce_vis(raw[:,-1]-raw[:,0]),reduce_vis(raw[:,-1]-raw[:,-3])]).astype('f8')

def inputs(dataset,k,t,side,m,delay=0,swap=None,labels=True):
    mode=MODES.index(m);s,v,d,side2,truth=dataset.batch(k,t,side,np.full(len(k),mode),visual_delay=delay,labels=labels)
    if swap is not None:v=swap
    idx=dataset.begin[k]+t;raw=dataset.z[idx,side,:12]
    present=np.repeat(USE[mode,1:], [5,7])
    def past(step):
        z=dataset.z[idx-step,side,:12]
        return np.where(present,z,np.nan)
    last=past(0);hold=np.broadcast_to(np.nan_to_num(last,nan=0.)[:,None,:],(len(t),3,OUTPUT)).copy()
    design_=design(s,v,side)
    return {'s':s,'v':v,'d':d,'side':side2,'y':truth,'hold':hold,'last':last,'prior2':past(2),'prior4':past(4),'x':design_}

def extrapolate(batch,window,damping):
    last=batch['last'];before=batch['prior'+str(window)]
    velocity=np.nan_to_num((last-before)/window,nan=0.)
    return batch['hold']+velocity[:,None,:]*LEADS[None,:,None]*damping

def weights(keys,records):
    groups=defaultdict(list)
    for ki in np.unique(keys):groups[records[ki].meta['task']].append(ki)
    count=np.bincount(keys,minlength=len(records))
    return np.asarray([1/(len(groups[records[ki].meta['task']])*count[ki]) for ki in keys])

def fit_linear(x,y,obs_weights):
    # All outputs with the same missing-sample pattern share one decomposition.
    targets=y.reshape(len(x),-1);reg=[.2,2.,20.,200.]
    coeff=np.zeros((len(reg),x.shape[1],targets.shape[1]));groups=defaultdict(list)
    for col in range(targets.shape[1]):groups[np.isfinite(targets[:,col]).tobytes()].append(col)
    for mask,cols in groups.items():
        ok=np.frombuffer(mask,dtype=bool)
        if ok.sum()<4:continue
        xx=x[ok];sub=targets[ok][:,cols];w=obs_weights[ok];w=w/w.sum()*len(w)
        xc=np.average(xx,axis=0,weights=w);yc=np.average(sub,axis=0,weights=w)
        xx=xx-xc;sub=sub-yc
        keep=np.flatnonzero((np.abs(xx).max(0)>1.e-8)&(np.arange(x.shape[1])!=0))
        if len(keep):
            xx=xx[:,keep];vals,vec=np.linalg.eigh((xx.T*w)@xx);b=vec.T@((xx.T*w)@sub)
        for i,lam in enumerate(reg):
            if len(keep):
                a=vec@(b/(np.maximum(vals,0)+lam)[:,None]);coeff[i][np.ix_(keep,cols)]=a;coeff[i][0,cols]=yc-xc[keep]@a
            else:coeff[i][0,cols]=yc
    return coeff

def scores(estimates,truth,k,records):
    err=np.abs(estimates-truth)
    q=np.stack([mean(err[:,:,group],2) for group in GROUPS],axis=2)
    return source_mean(q,k,records)

def linear_predict(batch,coeff):
    return (batch['hold']+(batch['x']@coeff).reshape(-1,3,12)).astype('f4')
def run(feature):
    folder=FOLDER/'controls'/feature;folder.mkdir(exist_ok=True,parents=True)
    if (folder/'FIT.json').exists():return
    fit=Dataset(records(['fit'],feature));dev=Dataset(records(['development'],feature))
    a=fit.schedule(48);b=dev.schedule(48);arrays={};settings={}
    for src in SOURCES:
        z=SOURCES.index(src);aa=tuple(v[fit.dom[a[0]]==z] for v in a);bb=tuple(v[dev.dom[b[0]]==z] for v in b)
        w=weights(aa[0],fit.streams)
        for mode in MODES:
            x=inputs(fit,*aa,mode);v=inputs(dev,*bb,mode)
            raw=fit_linear(x['x'],x['y']-x['hold'],w)
            validation=np.stack([scores(linear_predict(v,row),v['y'],bb[0],dev.streams) for row in raw])
            selected=np.nanargmin(validation,axis=0);co=np.zeros_like(raw[0])
            cands=[(window,damp) for window in [2,4] for damp in [0.,.25,.5,.75,1.]]
            phys=np.stack([scores(extrapolate(v,*n),v['y'],bb[0],dev.streams) for n in cands]);idx=np.nanargmin(phys,axis=0)
            for j in range(3):
                for g,sl in enumerate(GROUPS):
                    cols=np.arange(12)[sl]+12*j;co[:,cols]=raw[selected[j,g]][:,cols]
            name=src+'_'+mode;arrays[name]=co
            settings[name]={'physical':[[cands[i] for i in row] for row in idx],'ridge_penalties':[[[.2,2.,20.,200.][i] for i in row] for row in selected]}
    dest=folder/'ridge.npz';np.savez_compressed(dest,**arrays);save(folder/'FIT.json',{'source_plan':sha(FOLDER/'FIT-PLAN.json'),'coef':sha(dest),'settings':settings})

def physical_forecast(batch,config):
    out=batch['hold'].copy()
    for h in range(3):
        for g,sl in enumerate(GROUPS):
            win,damp=config[h][g]
            out[:,h,sl]=extrapolate(batch,win,damp)[:,h,sl]
    return out
if __name__=='__main__':run(sys.argv[1])

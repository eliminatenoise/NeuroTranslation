"""Fit matched movement, cue and muscle baselines and select regularization on development people."""
import argparse
from pathlib import Path
import time
import numpy as np
from data import HERE,H,MODES,PIP,load,select,anchor,template,block_weights,fast_risk,velocity,checkpoint,read,save,sha
PENALTIES=(.003,.02,.1,.5,2.)
def summaries(a):
    return np.concatenate((a[:,-1],a.mean(1),a[:,-1]-a[:,-3],a[:,-1]-a[:,0]),axis=1)
def design(d,mode):
    features=[]
    if 'P' in mode:
        p=np.nan_to_num(d['pose'])/30;s=np.nan_to_num(d['step'])/12
        features.extend((summaries(p),s[:,-1],s[:,-3:].mean(1),np.isfinite(d['pose'][:,-1]).astype('f4')))
    if 'E' in mode:
        features.append(summaries(d['energy']))
    return np.concatenate(features,axis=1).astype(np.float64)
def scale(x,w):
    mu=w@x;sd=np.sqrt(np.maximum(w@((x-mu)**2),.001));return mu,sd
def matrix(x,mu,sd):
    return np.column_stack((np.ones(len(x)),np.clip((x-mu)/sd,-6,6)))
def fits(d,mode,t,known):
    raw=design(d,mode);initial=anchor(d,t,mode,known)
    target=(d['y']-initial).reshape(len(raw),-1)
    params={p:{} for p in PENALTIES}
    for j in range(7):
        ids=np.flatnonzero(d['key'][:,5]==j);x=raw[ids];y=target[ids].astype(float);w=block_weights(d['key'][ids])
        mu,sd=scale(x,w);z=matrix(x,mu,sd);weights={p:np.zeros((z.shape[1],36)) for p in PENALTIES}
        masks={}
        for out in range(36):
            k=np.packbits(np.isfinite(y[:,out])).tobytes();masks.setdefault(k,[]).append(out)
        for cols in masks.values():
            keep=np.isfinite(y[:,cols[0]])
            if not keep.any():continue
            ww=w[keep]/w[keep].sum();v=z[keep];g=(v.T*ww)@v;b=(v.T*ww)@y[np.ix_(keep,cols)]
            reg=np.eye(len(g));reg[0,0]=1.e-8
            for penalty in PENALTIES:weights[penalty][:,cols]=np.linalg.solve(g+penalty*reg,b)
        for p in PENALTIES:params[p].update({f'p{j}mean':mu,f'p{j}sd':sd,f'p{j}weights':weights[p]})
    return params
def predict(d,mode,t,bank,known):
    x=design(d,mode);a=anchor(d,t,mode,known).astype(np.float64)
    for j in range(7):
        ids=np.flatnonzero(d['key'][:,5]==j)
        if not len(ids):continue
        pre=f'p{j}';a[ids]+=(matrix(x[ids],bank[pre+'mean'],bank[pre+'sd'])@bank[pre+'weights']).reshape(-1,3,12)
    return a.astype('f4')
def train(scope):
    dest=HERE/'linear'/scope;dest.mkdir(parents=True,exist_ok=True)
    f=load('fit');d=load('development');k=read(HERE/'UNSEEN-MOVEMENTS.json')
    known=list(range(40)) if scope=='all' else k['fit_identities']
    if scope!='all':f=select(f,np.isin(f['key'][:,4],known));d=select(d,np.isin(d['key'][:,4],k['unseen_development']))
    t=template(f,known);checkpoint(dest/'template.npz',values=t)
    proof={};outputs={}
    for mode in MODES:
        params=fits(f,mode,t,known);vals=[]
        for penalty,v in params.items():
            pred=predict(d,mode,t,v,known);vals.append((fast_risk(d,pred),penalty))
        score,penalty=min(vals);checkpoint(dest/(mode+'.npz'),**params[penalty]);proof[mode]={'grid':vals,'penalty':penalty,'development':score,'sha256':sha(dest/(mode+'.npz'))}
        outputs[mode]=predict(d,mode,t,params[penalty],known);print(scope,mode,round(score,3),flush=True)
    v=velocity(d);damping=[]
    from data import errors,unit_mean
    for h in range(3):
        grid=[(unit_mean(d['key'],errors(d['y'],v*s)[:,h]),s) for s in (0,.20,.40,.60,.80,1.)]
        damping.append(min(grid)[1])
    checkpoint(dest/'development.npz',**outputs,key=d['key'])
    save(dest/'FIT.json',{'modes':proof,'known':known,'damping':damping,'template':sha(dest/'template.npz'),'selection':'0.8 times four middle-joint MAE plus 0.2 times twelve-joint MAE at +300 ms, participant-, cue- and phase-balanced.'})
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('scope',choices=('all','unseen'))
    train(parser.parse_args().scope)

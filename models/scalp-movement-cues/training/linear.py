"""Linear band-power, filter bank common spatial patterns and covariance-space decoders."""
import argparse
from pathlib import Path
import time

import numpy as np
from scipy.linalg import eigh
from scipy.optimize import minimize
from scipy.special import expit
from common import HERE,H,CONDITIONS,load_role,eligible,balanced_weights,probabilities,metrics,read,save,sha

PENALTIES=(.001,.01,.1,1.)
C=22
TRI=np.triu_indices(C)

def unpack(a):
    v=np.empty((*a.shape[:-1],C,C),np.float64)
    v[...,TRI[0],TRI[1]]=a;v[...,TRI[1],TRI[0]]=a
    return v

def spect(a,h,baseline=False):
    if baseline:
        pre=a[:,:4];return np.concatenate((pre.mean(1),pre[:,2:].mean(1)-pre[:,:2].mean(1)),axis=1).reshape(len(a),-1)
    pre=a[:,:4].mean(1);post=a[:,4:4+2*h]
    half=post.shape[1]//2
    return np.concatenate((post.mean(1)-pre,post[:,half:].mean(1)-post[:,:half].mean(1)),axis=1).reshape(len(a),-1)

def sym_power(a,power):
    v,u=np.linalg.eigh(a)
    return (u*np.maximum(v,1.e-9)**power)@u.swapaxes(-1,-2)

def fit_projection(d,ix,h,method):
    cov=unpack(d['cov'][ix,h]);y=d['y'][ix];w=balanced_weights(d['person'][ix],y)
    means=[]
    for k in (0,1):
        wk=w*(y==k);means.append(np.einsum('n,nbij->bij',wk/wk.sum(),cov,optimize=True))
    zero,one=means
    eye=np.eye(C)/C
    if method=='csp':
        filters=[]
        for a,b in zip(zero,one,strict=True):
            a=.9*a+.1*eye;b=.9*b+.1*eye
            _,vec=eigh(b,a+b)
            filters.append(vec[:,[0,1,2,-3,-2,-1]])
        return np.asarray(filters)
    return np.stack([sym_power(.9*.5*(a+b)+.1*eye,-.5) for a,b in zip(zero,one,strict=True)])

def cov_features(d,ix,h,method,projection):
    later=unpack(d['cov'][ix,h]);earlier=unpack(d['cov'][ix,0])
    def features(cov):
        if method=='csp':
            variances=np.einsum('bif,nbij,bjf->nbf',projection,cov,projection,optimize=True)
            return np.log(np.maximum(variances,1e-10)).reshape(len(ix),-1)
        data=.9*cov+.1*np.eye(C)/C
        norm=projection[None]@data@projection[None]
        vals,vecs=np.linalg.eigh(norm)
        matrix=(vecs*np.log(np.maximum(vals,1.e-9))[...,None,:])@vecs.swapaxes(-1,-2)
        upper=matrix[...,TRI[0],TRI[1]]
        upper*=np.where(TRI[0]==TRI[1],1.,np.sqrt(2))
        return upper.reshape(len(ix),-1)
    post=features(later)
    pre=features(earlier)
    return np.concatenate((post,post-pre),axis=1)

def logistic(x,y,w,penalty):
    w=w/w.sum()
    def loss(v):
        score=x@v[:-1]+v[-1]
        error=w*(expit(score)-y)
        obj=w@(np.logaddexp(0,score)-y*score)+.5*penalty*(v[:-1]@v[:-1])
        return obj,np.r_[x.T@error+penalty*v[:-1],error.sum()]
    opt=minimize(loss,np.zeros(x.shape[1]+1),jac=True,method='L-BFGS-B',options={'maxiter':150,'ftol':1.e-9})
    return opt.x,opt.nit

def assemble(d,ix,h,method,proj=None):
    if method in ('tangent','csp'):return cov_features(d,ix,h,method,proj)
    key='common' if method=='pre' else method
    return spect(d[key][ix],h,method=='pre').astype(np.float64)

def fit_model(method):
    key='cov' if method in ('csp','tangent') else ('common' if method=='pre' else method)
    fit=load_role('fit',[key]);dev=load_role('development',[key])
    target=HERE/'linear';target.mkdir(exist_ok=True,parents=True)
    bank={};summaries={};started=time.monotonic();allp=np.full((len(dev['y']),3),np.nan)
    for h in (1,2,3):
        for kind in range(4):
            f=np.flatnonzero(eligible(fit,h)&(fit['kind']==kind));v=np.flatnonzero(eligible(dev,h)&(dev['kind']==kind))
            proj=fit_projection(fit,f,h,method) if method in ('csp','tangent') else None
            x=assemble(fit,f,h,method,proj);z=assemble(dev,v,h,method,proj)
            weights=balanced_weights(fit['person'][f],fit['y'][f]);mean=weights@x
            sd=np.sqrt(np.maximum(weights@((x-mean)**2),1.e-8))
            x=np.clip((x-mean)/sd,-8,8);z=np.clip((z-mean)/sd,-8,8)
            best=None;grid=[]
            for penalty in PENALTIES:
                coef,it=logistic(x,fit['y'][f],weights,penalty)
                p=probabilities(z@coef[:-1]+coef[-1])
                m=metrics(dev['y'][v],dev['person'][v],p)['mean'];grid.append([penalty,m,it])
                if best is None or m['log_loss']<best[0]:best=(m['log_loss'],penalty,coef,p)
            prefix=f'h{h}k{kind}_';bank[prefix+'mean']=mean;bank[prefix+'sd']=sd;bank[prefix+'coef']=best[2]
            if proj is not None:bank[prefix+'projection']=proj
            allp[v,h-1]=best[3];summaries[prefix]={'penalty':best[1],'grid':grid}
    np.savez_compressed(target/(method+'.npz'),**bank)
    np.savez_compressed(target/(method+'-dev.npz'),p=allp)
    save(target/(method+'.json'),{'method':method,'grid':summaries,'seconds':time.monotonic()-started,'weights':sha(target/(method+'.npz'))})
    print(method,'done',round(time.monotonic()-started,1),flush=True)

def predict(d,method,bank,source=''):
    p=np.full((len(d['y']),3),np.nan)
    for h in (1,2,3):
        for kind in np.unique(d['kind']):
            ix=np.flatnonzero(eligible(d,h)&(d['kind']==kind))
            if not len(ix):continue
            prefix=f'h{h}k{kind}_';v=assemble(d,ix,h,method,bank.get(prefix+'projection'))
            z=np.clip((v-bank[prefix+'mean'])/bank[prefix+'sd'],-8,8);w=bank[prefix+'coef']
            p[ix,h-1]=probabilities(z@w[:-1]+w[-1])
    return p

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('methods',nargs='+',choices=['common','full','central','outer','pre','csp','tangent'])
    for method in parser.parse_args().methods:fit_model(method)

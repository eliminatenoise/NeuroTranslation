"""Adjust a fixed cue decoder using only the earlier labelled trials of one person."""
import numpy as np
from scipy.special import expit, logit
from common import eligible,balanced_weights,metrics
from linear import spect

OPTIONS=('fixed','bias','prototype','ridge_0.25','ridge_1','ridge_4')
BUDGETS=(4,8,'all')

def fit_projection(d):
    bank={}
    for h in (1,2,3):
        for k in range(4):
            ix=np.flatnonzero(eligible(d,h)&(d['kind']==k));a=spect(d['common'][ix],h).astype(float)
            w=balanced_weights(d['person'][ix],d['y'][ix]);mu=w@a;sd=np.maximum(.06,np.sqrt(w@((a-mu)**2)))
            z=np.clip((a-mu)/sd,-6,6);v,u=np.linalg.eigh((z*w[:,None]).T@z)
            proj=u[:,-16:]/np.sqrt(np.maximum(v[-16:],.25))
            pre=f'h{h}k{k}_';bank[pre+'mu']=mu;bank[pre+'sd']=sd;bank[pre+'projection']=proj
    return bank

def coordinates(d,h,bank):
    x=np.full((len(d['person']),16),np.nan)
    for k in np.unique(d['kind']):
        ix=np.flatnonzero(eligible(d,h)&(d['kind']==k));prefix=f'h{h}k{k}_'
        raw=spect(d['common'][ix],h)
        x[ix]=np.clip((raw-bank[prefix+'mu'])/bank[prefix+'sd'],-6,6)@bank[prefix+'projection']
    return x

def adjust(x,base,y,ix,scores,option):
    if option=='fixed' or not len(y):return expit(scores)
    base=logit(np.clip(base,1.e-6,1-1.e-6));n=len(y)
    if option=='prototype':
        if not (np.any(y==0) and np.any(y==1)):return expit(scores)
        a=x[y==0].mean(0);b=x[y==1].mean(0)
        delta=(ix-(a+b)/2)@(b-a)/np.sqrt(x.shape[1])
        return expit(scores+(n/(n+12))*np.clip(delta,-4,4))
    if option=='bias':x=x[:,:0];ix=ix[:,:0];penalty=1.
    else:penalty=float(option.split('_')[1])
    design=np.column_stack((x,np.ones(n)));coef=np.zeros(design.shape[1])
    reg=np.r_[np.full(x.shape[1],penalty),.35]
    for _ in range(9):
        q=expit(base+design@coef)
        hess=design.T@(design*(q*(1-q))[:,None])/n+np.diag(reg)
        step=np.linalg.solve(hess,design.T@(q-y)/n+reg*coef);coef-=step
        if np.abs(step).max()<1.e-7:break
    return expit(scores+ix@coef[:-1]+coef[-1])

def calibrated(d,base,support,bank,options):
    out={str(b):{o:np.full_like(base,np.nan) for o in opts} for b,opts in options.items()}
    counts={str(b):{} for b in options}
    for h in (1,2,3):
        coords=coordinates(d,h,bank)
        for kind in np.unique(d['kind']):
            for person in np.unique(d['person']):
                both=(d['person']==person)&(d['kind']==kind)&eligible(d,h)
                earlier=np.flatnonzero(both&(d['repeat']==0)&(support>=0))
                earlier=earlier[np.lexsort((d['onset'][earlier],d['run'][earlier]))]
                assess=np.flatnonzero(both&(d['repeat']>0))
                if not len(assess):continue
                log=logit(np.clip(base[assess,h-1],1.e-6,1-1.e-6))
                for budget,opts in options.items():
                    n=len(earlier) if budget=='all' else min(len(earlier),int(budget))
                    sel=earlier[:n];counts[str(budget)][f'{h}/{kind}/{person}']=n
                    for method in opts:
                        out[str(budget)][method][assess,h-1]=adjust(coords[sel],base[sel,h-1],support[sel],coords[assess],log,method)
    return out,counts

import numpy as np
from scipy.special import expit,logit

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

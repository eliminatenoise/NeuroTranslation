import numpy as np
from scipy.special import expit

def coarse(x):
    m=x.reshape(len(x),5,8,47)
    pooled=np.stack([m[:,a:b,2*j:2*j+2,:31].mean((1,2))for a,b in ((0,2),(2,5))for j in range(4)],1)
    return np.column_stack([pooled.reshape(len(x),-1),x[:,0,31:]])

def design(bank,idx,kind,mode):
    end=bank.rows[idx,2];t=bank.elapsed[end];sp=bank.speed
    if kind=='time':return np.column_stack([np.log1p(t),np.sqrt(t.clip(0)),np.sin(t),np.cos(t),np.sin(t*2),np.cos(t*2)])
    if kind=='motion-time':
        return np.column_stack([design(bank,idx,'time',0),sp[end],sp[end-1],sp[end-2],sp[end]**2,np.log1p(1000*sp[end])])
    parts=[]
    if mode!=1:
        last=bank.x[end].copy()
        if kind=='static':last[:,:,10]=0.
        c=coarse(last);parts.append(c)
        if kind=='history':
            first=bank.x[end-3].copy();first[:,:,10]=0.
            parts.extend([c-coarse(bank.x[end-1]),c-coarse(first)])
    if mode!=0:
        now=np.log1p(np.maximum(0,bank.grid[end]));earlier=np.log1p(np.maximum(0,bank.grid[end-1]))
        parts.extend([now,np.log1p(np.maximum(0,bank.grid[end].sum(1)))[:,None]])
        if kind=='history':parts.extend([now-earlier,now-np.log1p(np.maximum(0,bank.grid[end-3]))])
    return np.nan_to_num(np.column_stack(parts)).astype('f8')

def apply(x,par):
    z=np.column_stack([np.ones(len(x)),(x-par['center'])/par['scale']])
    out=np.einsum('nx,hxy->nhy',z,par['coef'],optimize=True)
    # The ranking of the unconstrained least-squares event estimate is retained by this monotone link.
    prob=expit(4*(out[:,:,0]-.5));tot=np.expm1(np.clip(out[:,:,1],0,8));direct=np.expm1(np.clip(out[:,:,2:],0,8))
    sums=direct.sum(-1,keepdims=True)
    share=np.divide(direct,sums,out=np.full_like(direct,1/40),where=sums>0)
    return np.concatenate([prob[...,None],tot[...,None],tot[...,None]*share],axis=-1).astype('f4')

def direct(bank,idx,mode,name,settings):
    n=len(idx);end=bank.rows[idx,2]
    if name=='hold':
        if mode==0:region=np.repeat(np.asarray(settings['median_grid'],dtype='f4')[None],n,axis=0);total=np.full(n,settings['median_total']);event=np.full(n,settings['fraction_event'])
        else:region=bank.grid[end];total=region.sum(-1);event=(total>=1).astype('f4')
    elif name=='stillness':
        score=np.exp(-bank.speed[end]/.05)
        # The raw stillness comparison is for ranking only. It has no physical force calibration.
        o=np.full((n,3,42),np.nan,'f4');o[:,:,0]=score[:,None];return o
    else:raise ValueError(name)
    a=np.column_stack([event,total,region]).astype('f4');return np.repeat(a[:,None,:],3,axis=1)

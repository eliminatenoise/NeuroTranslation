"""Build dimensionless motion features from five earlier 2D or 3D poses."""

import numpy as np

# Projected camera landmarks in fixed left/right pairs. Keep names separate from archive-specific marker names.
KEYS=("left-shoulder","right-shoulder","left-elbow","right-elbow","left","right",
      "left-hip","right-hip","left-knee","right-knee","left-ankle","right-ankle")
INDEX=np.array([11,12,13,14,15,16,23,24,25,26,27,28])
NEAR=np.array([6,7,0,1,2,3,0,1,6,7,8,9])
SITES=("shoulder","elbow","wrist","hip","knee","ankle")
LEAD=.12
NFEATURE=21

def features(x,time,joint):
    """x: rows by 5 times by 12 joints by image or world coordinates. time relative to issue, seconds."""
    x=np.asarray(x,dtype=np.float64)
    time=np.asarray(time,dtype=np.float64)
    joint=np.asarray(joint,int)
    n=len(x);ix=np.arange(n)
    assert x.ndim==4 and x.shape[:3]==(n,5,12) and x.shape[3] in (2,3)
    assert time.shape==(n,5) and joint.shape==(n,)
    assert (np.abs(time[:,-1])<1e-8).all() and (np.diff(time,axis=1)>0).all()
    valid=np.isfinite(x).all(-1)
    current=x[:,-1];end=valid[:,-1]
    count=end.sum(1)
    clean=np.where(valid[...,None],x,0.)
    center=clean[:,-1].sum(axis=1)/np.maximum(count,1)[:,None]
    r2=np.where(end,((np.where(end[...,None],current,center[:,None])-center[:,None])**2).sum(-1),0).sum(1)
    radius=np.sqrt(r2/np.maximum(count,1))
    origin=current[ix,joint]
    safe=(count>=3)&end[ix,joint]&(radius>1e-6)&(valid[ix,:,joint].sum(1)>=3)
    scale=np.where(safe,radius,1.)
    both=valid&end[:,None,:]
    diff=np.where(both[...,None],clean[:,-1:]-clean,0.)
    allmean=diff.sum(2)/np.maximum(both.sum(2),1)[...,None]
    v=np.stack((diff[ix,:,joint],diff[ix,:,NEAR[joint]],diff[ix,:,joint^1],allmean),axis=2)
    m=np.stack((both[ix,:,joint],both[ix,:,NEAR[joint]],both[ix,:,joint^1],both.sum(2)>=2),axis=2)
    v*=LEAD/np.maximum(-time,LEAD/8)[:,:,None,None]/scale[:,None,None,None]
    size=np.linalg.norm(v,axis=-1)
    v*=np.minimum(1.,2.5/np.maximum(size,1e-12))[...,None];v*=m[...,None]
    gram=np.einsum("ntci,ntdi->ntcd",v,v)
    norms=np.sqrt(np.maximum(0.,gram.diagonal(axis1=-2,axis2=-1)))
    a,b=np.triu_indices(4,k=1)
    kind=np.broadcast_to(np.eye(6)[joint//2,None,:],(n,5,6))
    f=np.concatenate((norms,gram[:,:,a,b],m,time[...,None]/LEAD,kind),axis=-1)
    assert f.shape==(n,5,NFEATURE)
    return f.astype("float32"),v.astype("float32"),scale,origin,safe

def blend_weights(f,v,coef):
    return np.einsum("ntci,ntc->ni",v,coef)

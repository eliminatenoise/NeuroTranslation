"""Scale-free image histories and bend angles for two elbows and two knees."""

import numpy as np

LANDMARKS = ("left shoulder","right shoulder","left elbow","right elbow","left wrist","right wrist",
             "left pelvis","right pelvis","left knee","right knee","left ankle","right ankle")
JOINTS = ("left elbow","right elbow","left knee","right knee")
CHAINS = ((0,2,4),(1,3,5),(6,8,10),(7,9,11))
SEGMENTS = ((0,6),(1,7),(0,2),(1,3),(2,4),(3,5),(6,8),(7,9),(8,10),(9,11))
STEPS, WIDTH, LEAD = 8, 64, 7


def bend(p, chain):
    a,b,c=chain
    upper=p[...,b,:]-p[...,a,:]
    lower=p[...,c,:]-p[...,b,:]
    top,bottom=np.linalg.norm(upper,axis=-1),np.linalg.norm(lower,axis=-1)
    product=top*bottom
    cs=np.divide(np.sum(upper*lower,axis=-1),product,out=np.full(product.shape,np.nan),
                 where=np.isfinite(product)&(product>1e-10))
    return np.rad2deg(np.arccos(np.clip(cs,-1,1))),top,bottom


def frame_radius(xy):
    lengths=np.stack([np.linalg.norm(xy[:,a]-xy[:,b],axis=-1) for a,b in SEGMENTS],axis=1)
    valid=np.isfinite(lengths)&(lengths>1e-8)
    ordered=np.sort(np.where(valid,lengths,np.inf),axis=1)
    count=valid.sum(axis=1)
    rows=np.arange(len(xy));last=np.maximum(0,count-1)
    radius=(ordered[rows,last//2]+ordered[rows,count//2])/2
    radius[count<2]=np.nan
    return radius


def phase(angle, centers, step):
    # All candidates and their subsequent bend were available by the latest
    # observation. Missing historical cycles fall back to the current image.
    possible=np.arange(LEAD+3,121)
    offsets=np.array([0,1,2,4])
    output=angle[centers].copy()
    support=np.zeros(len(centers),np.float32)
    for begin in range(0,len(centers),256):
        c=centers[begin:begin+256]
        old=c[:,None]-possible[None,:]*step
        recent=c[:,None]-offsets[None,:]*step
        idx=old[:,:,None]-offsets[None,None,:]*step
        past=np.where(idx>=0,angle[np.maximum(idx,0)],np.nan)
        now=np.where(recent>=0,angle[np.maximum(recent,0)],np.nan)
        # Require the current angle and three paired observations for a match.
        diff=past-now[:,None,:]
        count=np.isfinite(diff).sum(axis=2)
        dist=np.sqrt(np.nansum(diff**2,axis=2)/np.maximum(1,count))
        end=old+LEAD*step
        next_bend=np.where(end>=0,angle[np.maximum(end,0)],np.nan)
        dist[(count<3)|~np.isfinite(diff[:,:,0])|~np.isfinite(next_bend)]=np.inf
        num=np.zeros(len(c));den=np.zeros(len(c));row=np.arange(len(c))
        for _ in range(5):
            k=np.argmin(dist,axis=1)
            d=dist[row,k];ok=np.isfinite(d)
            w=np.where(ok,1/(2+d),0.0)
            num+=w*np.where(ok,next_bend[row,k],0.);den+=w
            dist[np.abs(k[:,None]-np.arange(len(possible)))<5]=np.inf
        output[begin:begin+len(c)]=np.divide(num,den,out=angle[c].copy(),where=den>0)
        support[begin:begin+len(c)]=den>0
    return output,support


def frames_for_joint(xy, joint, step, centers=None):
    """Use a dense capture-clock array. A missing exposure is an all-NaN row."""
    xy=np.asarray(xy,float)
    if xy.ndim!=3 or xy.shape[1:]!=(12,2) or joint not in range(4) or step<1:
        raise ValueError("Expected a timed array of twelve 2D landmarks.")
    radius=frame_radius(xy)
    angle,upper,lower=bend(xy,CHAINS[joint])
    valid=np.isfinite(angle)&np.isfinite(radius)&(upper>.12*radius)&(lower>.12*radius)
    angle[~valid]=np.nan
    if centers is None: centers=np.arange(0,len(xy),step,dtype=int)
    centers=np.asarray(centers,int)
    if np.any((centers<0)|(centers>=len(xy))):raise ValueError("Camera centre outside the file.")
    offset=(np.arange(STEPS-1,-1,-1)*step)[None,:]
    timing=centers[:,None]-offset
    ok=valid[np.maximum(timing,0)]&(timing>=0)
    keep=ok[:,-1]&(ok.sum(axis=1)>=3)
    centers,timing=centers[keep],timing[keep]
    n=len(centers)
    if not n:return centers,np.empty((0,STEPS,WIDTH),np.float32),np.empty((0,5),np.float32)
    idx=np.maximum(timing,0)
    anchor=CHAINS[joint][1]
    side=joint%2
    pts=xy[idx]
    rel=(pts-pts[:,:,anchor:anchor+1])/radius[idx,None,None]
    prev=np.maximum(timing-step,0)
    delta=(pts-xy[prev])/radius[idx,None,None]
    delta[timing<step]=np.nan
    if side:
        rel[:,:,:,0]*=-1;delta[:,:,:,0]*=-1
    visible=np.isfinite(rel).all(axis=-1)&(timing>=0)[:,:,None]
    motion=np.isfinite(delta).all(axis=-1)&visible
    parts=np.concatenate((np.where(visible[:,:,:,None],rel,0),
                          np.where(motion[:,:,:,None],delta,0),
                          visible[:,:,:,None].astype(float)),axis=3)
    tokens=np.zeros((n,STEPS,WIDTH),np.float32)
    tokens[:,:,:60]=np.clip(parts[:,:,np.arange(12)^side].reshape(n,STEPS,60),-6,6)
    tokens[:,:,60]=1 if joint<2 else -1
    tokens[:,:,61]=np.nan_to_num(angle[idx]/180)
    tokens[:,:,62]=np.nan_to_num(upper[idx]/radius[idx],posinf=0,neginf=0).clip(0,5)
    tokens[:,:,63]=np.nan_to_num(lower[idx]/radius[idx],posinf=0,neginf=0).clip(0,5)
    tokens[timing<0]=0
    last=angle[centers]
    # The newest valid preceding observation for a fair constant-speed control.
    past=np.where(timing>=0,angle[idx],np.nan)
    col=np.where(np.isfinite(past[:,:-1]),np.arange(STEPS-1),-1).max(axis=1)
    previous=past[np.arange(n),col]
    velocity=(last+(last-previous)*LEAD/(STEPS-1-col)).clip(0,180)
    match,supported=phase(angle,centers,step)
    controls=np.column_stack((last,velocity,match,supported,ok[keep].sum(1)/STEPS)).astype(np.float32)
    if not np.isfinite(tokens).all() or not np.isfinite(controls).all():raise ValueError("Nonfinite model input.")
    return centers,tokens,controls


def conservative_phone_positions(camera):
    """Remove low-confidence and incomplete support from the source's centred filter."""
    visible=(np.isfinite(camera[:,:,:2]).all(axis=2)&(camera[:,:,2]>.8))
    marks=np.stack([np.convolve(visible[:,k].astype(int),np.ones(11,int),"same")==11
                    for k in range(12)],axis=1)
    return np.where(marks[:,:,None],camera[:,:,:2],np.nan)

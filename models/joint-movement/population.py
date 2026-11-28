"""Permutation-invariant summaries of recorded events across local electrodes or clusters."""
import numpy as np

NAMES=('mean','standard deviation','fraction active','fraction with at least two events',
       '10th percentile','25th percentile','median','75th percentile','90th percentile',
       '95th percentile','root mean square','maximum')
EDGES=(250,500,1000,1500,2200,3200,4800,7000,10000)

def population(counts):
    v=np.asarray(counts)
    if v.ndim<1 or v.shape[-1]==0 or not np.isfinite(v).all() or np.any(v<0):
        raise ValueError('Supply nonnegative counts for the full local roster.')
    qs=np.quantile(v,[.1,.25,.5,.75,.9,.95],axis=-1)
    cols=[v.mean(-1),v.std(-1),(v>0).mean(-1),(v>=2).mean(-1),*qs,np.sqrt((v.astype(float)**2).mean(-1)),v.max(-1)]
    return np.stack(cols,axis=-1).astype(np.float32)

def power_bands(windows,rate):
    raw=np.asarray(windows,dtype=float)
    n=raw.shape[-1]
    if abs(n/rate-.02)>1e-6 or rate/2<=EDGES[-1]:raise ValueError('Expected 20 ms of audio covering all eight bands.')
    taper=np.hanning(n);f=np.fft.rfftfreq(n,1/rate)
    z=np.fft.rfft((raw-raw.mean(-1,keepdims=True))*taper,axis=-1)
    power=2*(z.real**2+z.imag**2)/(n*np.sum(taper*taper))
    return np.log1p(np.stack([power[...,(f>=l)&(f<h)].sum(-1) for l,h in zip(EDGES[:-1],EDGES[1:])],axis=-1)).astype(np.float32)

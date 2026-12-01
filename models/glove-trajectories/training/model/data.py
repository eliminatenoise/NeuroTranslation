"""Source-separated observation histories, measurement targets and participant-balanced scoring."""
from pathlib import Path
import sys
import numpy as np
H=Path(__file__).resolve().parents[1];sys.path.insert(0,str(H))
from protocol import CACHE,SEED,roles,read,save,sha
sys.path.insert(0,str(H/'source'))
from recordings import CUES,PHASES,JOINTS,PIP,LEADS
HERE=H/'model'
MODES=('CPE','CP','CE','PE','P','E')

def select(d,idx):
    return {k:v[idx] for k,v in d.items() if isinstance(v,np.ndarray) and len(v)==len(d['key'])}

def load(role,targets=True):
    db=5 if role=='external' else 1;manifest=read(H/'source/PACKETS.json')
    idx={(r['source'],r['person']):r for r in manifest['index']};parts=[]
    for person in roles()[role]:
        if (db,person) not in idx:raise ValueError(f'Missing independently assigned participant {db}/{person}')
        row=idx[db,person];base=CACHE/'packets'/str(db)
        p=base/f'{person:02d}-past.npz'
        if sha(p)!=row['past']:raise ValueError('Changed observation file')
        with np.load(p,allow_pickle=False) as z:d=dict(z)
        if targets:
            a=base/f'{person:02d}-answers.npz'
            if sha(a)!=row['answers']:raise ValueError('Changed answer file')
            with np.load(a,allow_pickle=False) as z:
                if not np.array_equal(z['key'],d['key']):raise ValueError('Misaligned target keys')
                d.update(y=z['y'],crossed=z['crossed'])
        parts.append(d)
    d={k:np.concatenate([v[k] for v in parts]) for k in parts[0]}
    d['energy']=muscle_features(d['emg']);return d

def muscle_features(a):
    """A channel permutation leaves the rank, activity and cross-time products unchanged."""
    n,t,c=a.shape;valid=np.isfinite(a);safe=np.nan_to_num(a,nan=0,posinf=0,neginf=0).clip(-8,8)
    nf=valid.sum(2);rank=np.sort(np.where(valid,safe,np.inf),axis=2)
    pos=np.maximum(nf-1,0)[:,:,None]*np.linspace(0,1,8)
    lo=pos.astype(int);hi=np.minimum(lo+1,np.maximum(nf-1,0)[:,:,None])
    v0=np.take_along_axis(rank,lo,axis=2);v1=np.take_along_axis(rank,hi,axis=2)
    with np.errstate(invalid='ignore'):q=np.where(nf[:,:,None]>0,v0+(pos-lo)*(v1-v0),0)
    agree=np.einsum('ntc,nsc->nts',valid.astype('f4'),valid.astype('f4'),optimize=True)
    gram=np.einsum('ntc,nsc->nts',safe,safe,optimize=True)/np.maximum(agree,1)
    mass=np.maximum(nf,1);avg=safe.sum(2)/mass
    active=((safe>np.log(2))&valid).sum(2)/mass
    changed=(np.abs(safe-safe[:,:1])*valid*valid[:,:1]).sum(2)/mass
    return np.concatenate((q,gram/4,avg[:,:,None],active[:,:,None],changed[:,:,None]),axis=2).astype('f4')

def block_weights(keys):
    """Equal people, cues within people and issue phases within a cue."""
    enc=keys[:,0].astype('i8')*400+keys[:,4]*8+keys[:,5]
    codes,idx,n=np.unique(enc,return_inverse=True,return_counts=True)
    cues=codes//8
    _,ci,phase_count=np.unique(cues,return_inverse=True,return_counts=True)
    uc=np.unique(cues);_,pi,cue_count=np.unique(uc//50,return_inverse=True,return_counts=True)
    # enc uses 400 units/person, i.e. 50 cue slots.
    w=1/(n[idx]*phase_count[ci[idx]]*cue_count[pi[ci[idx]]])
    return w/w.sum()
def unit_mean(keys,values):
    keep=np.isfinite(values)
    if not keep.any():return float('nan')
    return float(block_weights(keys[keep])@values[keep].astype(float))
def errors(y,pred,joints=PIP):
    v=np.abs(y[...,joints]-pred[...,joints])
    finite=np.isfinite(v);counts=finite.sum(-1)
    return np.divide(np.nansum(v,axis=-1),counts,out=np.full(counts.shape,np.nan),where=counts>0)
def fast_risk(d,pred):
    a=errors(d['y'],pred)[:,1];b=errors(d['y'],pred,np.arange(12))[:,1]
    return .8*unit_mean(d['key'],a)+.2*unit_mean(d['key'],b)
def report(d,p,joints=PIP):
    result={};err=errors(d['y'],p,joints);subject=d['key'][:,0]
    for i,h in enumerate((100,300,600)):
        per={str(int(s)):unit_mean(d['key'][subject==s],err[subject==s,i]) for s in np.unique(subject) if np.isfinite(err[subject==s,i]).any()}
        result[str(h)]={'mean':float(np.mean(list(per.values()))),'individual':per,'rows':int(np.isfinite(err[:,i]).sum()),'participants':len(per)}
    return result
def template(d,known=None):
    if known is None:known=list(range(40))
    t=np.zeros((41,7,3,12),np.float32)
    y=d['y'];person=d['key'][:,0];cue=d['key'][:,4];phase=d['key'][:,5]
    for j in range(7):
        population=[]
        for c in known:
            a=(phase==j)&(cue==c)
            per=[np.nanmedian(y[a&(person==s)],axis=0) for s in np.unique(person[a])]
            if per:t[c,j]=np.nanmedian(np.stack(per),axis=0);population.append(t[c,j])
        if population:t[40,j]=np.nanmedian(np.stack(population),axis=0)
        for c in set(range(40))-set(known):t[c,j]=t[40,j]
    return np.nan_to_num(t)
def anchor(d,t,mode,known=None):
    cue=d['key'][:,4] if 'C' in mode else np.full(len(d['key']),40)
    if known is not None:cue=np.where(np.isin(cue,known),cue,40)
    return t[cue,d['key'][:,5]]
def velocity(d):
    # The last two measured per-bin displacements give a recent 100 ms velocity.
    slope=np.nan_to_num(d['step'][:,-2:]).mean(1)/.05
    return slope[:,None]*np.asarray(LEADS,'f4')[None,:,None]
def checkpoint(p,**arrays):
    p=Path(p);tmp=p.with_suffix('.partial.npz');np.savez_compressed(tmp,**arrays);tmp.replace(p)

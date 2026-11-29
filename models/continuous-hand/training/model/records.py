"""Causal histories on a regular physical clock. The feature path has no instruction or repetition input."""
from dataclasses import dataclass
from pathlib import Path
import sys
import numpy as np
from scipy.signal import lfilter
H=Path(__file__).resolve().parents[1];sys.path.insert(0,str(H))
from protocol import CACHE,read,save,sha,roles,SEED
LEADS=np.array([2,6,12],dtype=int)
PIP=np.array([1,4,7,10],dtype=int)
MODES=('body','middle','body-muscle','all','muscle','muscle-inertial','inertial')
OUTS={'motion':np.arange(12),'force':np.arange(12,18)}
INPUT_SIZE=18*3+16+7+5+3
WINDOW=8

def first_order(v,rate):
    """One-pole mean up to and including each observation, initialized from its first sample."""
    clean=np.nan_to_num(v,nan=0.).astype('f8')
    initial=clean[:1]*(1-rate)
    out,_=lfilter([rate],[1.,rate-1],clean,axis=0,zi=initial)
    return out

def normal_emg(raw):
    n,c=raw.shape;out=np.zeros((n,23),'f4')
    if not c:return out
    a=np.maximum(np.nan_to_num(raw,nan=0.).astype('f8'),0)
    prev=first_order(a,1/60)
    denom=np.vstack((a[:1],prev[:-1]))
    ratio=np.divide(a,denom,out=np.where(a>0,1.,0.),where=denom>1.e-15)
    z=np.log1p(np.clip(ratio,0,64));out[:,:c]=z
    quant=np.percentile(z,[0,25,50,75,100],axis=1).T
    out[:,16:21]=quant;out[:,21]=z.mean(1);out[:,22]=np.mean(ratio>2,axis=1)
    return out

def normal_acc(raw):
    n=raw.shape[0];out=np.zeros((n,5),'f4')
    if not raw.shape[1]:return out
    a=np.asarray(raw,'f8').reshape(n,-1,3)
    clean=np.nan_to_num(a,nan=0);base=first_order(clean,1/20)
    slow=np.vstack((base[:1],base[:-1]))
    scale=np.linalg.norm(slow,axis=2);tiny=np.maximum(np.median(scale,axis=1,keepdims=True)*.01,1.e-9)
    dyn=np.minimum(8.,np.linalg.norm(clean-slow,axis=2)/np.maximum(scale,tiny))
    jump=np.minimum(8.,np.linalg.norm(clean-np.concatenate((clean[:1],clean[:-1])),axis=2)/np.maximum(scale,tiny))
    out[:,0]=np.median(dyn,axis=1);out[:,1]=dyn.mean(1);out[:,2]=dyn.max(1)
    out[:,3]=np.median(jump,axis=1);out[:,4]=jump.max(1);return out

def flags(mode):
    return np.array([mode in ('body','middle','body-muscle','all'),mode in ('body-muscle','all','muscle','muscle-inertial'),
                    mode in ('all','muscle-inertial','inertial')],'f4')

@dataclass
class Stream:
    db:int
    person:int
    ex:int
    data:np.ndarray
    electric:np.ndarray
    accel:np.ndarray
    has_emg:bool
    has_acc:bool
    kind:str

    @classmethod
    def open(cls,db,person,row):
        p=CACHE/'streams'/str(db)/f"{person:02d}-{row['exercise']}.npz"
        if sha(p)!=row['stream_sha256']:raise ValueError('Stream identity differs')
        with np.load(p,allow_pickle=False) as z:
            if not np.all(np.diff(z['endpoint'])==row['bin_native_samples']):raise ValueError('Nonuniform source clock')
            v=z['values'];muscle=z['muscle'];inertial=z['inertial']
        return cls(db,person,row['exercise'],v,normal_emg(muscle),normal_acc(inertial),
                   muscle.shape[1]>0,inertial.shape[1]>0,row['kind'])

    def issues(self,stride=5):
        return np.arange(9,len(self.data),stride,dtype='i4')

    def key(self,indices):
        k=np.empty((len(indices),4),'i4');k[:,0]=self.db;k[:,1]=self.person;k[:,2]=self.ex;k[:,3]=indices;return k

    def features(self,indices,mode):
        return features(self.data,self.electric,self.accel,indices,mode,self.has_emg,self.has_acc)

    def answers(self,indices):
        # Kept out of the prediction path. Last issues are retained with the missing later measurements marked.
        end=indices[:,None]+LEADS;valid=end<len(self.data)
        out=self.data[np.minimum(end,len(self.data)-1)]-self.data[indices,None]
        return np.where(valid[:,:,None],out,np.nan).astype('f4')

def features(values,electric,accel,indices,mode,has_emg=True,has_acc=True):
    idx=indices[:,None]+np.arange(1-WINDOW,1)
    if not len(indices) or idx.min()<1 or indices.max()>=len(values):raise ValueError('Need nine past measurement bins')
    f=flags(mode);f[1]*=has_emg;f[2]*=has_acc
    cur=values[idx];last=values[indices,None]
    mask=np.isfinite(cur)&np.isfinite(last)
    if mode=='middle':
        available=np.zeros(values.shape[1],bool);available[PIP]=True;mask&=available
    rel=np.where(mask,cur-last,0);step=np.where(mask,cur-values[idx-1],0)
    phys=np.concatenate((np.clip(rel/15.,-8,8),np.clip(np.nan_to_num(step)/10.,-8,8),mask),axis=2).astype('f4')*f[0]
    emg=electric[idx]*f[1];inertial=accel[idx]*f[2]
    return np.concatenate((phys,emg,inertial,np.broadcast_to(f,(*idx.shape,3))),axis=2).astype('f4')

def load_streams(role,dbs=(1,5,2),kinds=('motion','force'),partial=False):
    records=[]
    for db in dbs:
        for who in roles()[str(db)][role]:
            f=H/'source/people'/f'{db}-{who:02d}.json'
            if partial and not f.exists():continue
            for row in read(f)['exercises']:
                if row['kind'] in kinds:records.append(Stream.open(db,who,row))
    return records

def physical(stream,ids):
    v=stream.data
    # Mean of the last two one-bin increments equals half the change across 100 ms.
    return np.nan_to_num((v[ids]-v[ids-2])*.5)[:,None,:]*LEADS[None,:,None]

def mask_outputs(array,kind):
    out=array.copy();out[...,OUTS['force' if kind=='motion' else 'motion']]=np.nan;return out

def file_loss(truth,pred,kind,lead=1):
    inds=PIP if kind=='motion' else OUTS['force'];diff=np.abs(truth[:,lead,inds].astype('f8')-pred[:,lead,inds])
    with np.errstate(invalid='ignore',divide='ignore'):
        row=np.divide(np.nansum(diff,axis=1),np.isfinite(diff).sum(1))
    return float(np.nanmean(row)) if np.isfinite(row).any() else None

def group_stat(rows):
    by={}
    for db,person,ex,score in rows:
        if score is not None:by.setdefault((db,person),[]).append(score)
    group={}
    for (db,who),v in by.items():group.setdefault(str(db),{})[str(who)]=float(np.mean(v))
    return {k:{'value':float(np.mean(list(v.values()))),'people':v} for k,v in group.items()}

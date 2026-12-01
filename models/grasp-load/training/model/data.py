"""Sensor-specific units and missingness in strictly elapsed histories."""
from dataclasses import dataclass
from pathlib import Path
import json,sys
import numpy as np
H=Path(__file__).resolve().parents[1];sys.path.insert(0,str(H));from protocol import H,CACHE,read,save,sha,SEED
SOURCES=('brml','reach','handdata');DOMAINS={s:i for i,s in enumerate(SOURCES)};DOMAINS['gala']=0
INDEX={'brml':'BRML','reach':'REACH','handdata':'HANDDATA','gala':'GALA'}
MODE_NAMES=['bend','load','paired','body','body-load','all','muscle']
USE=np.asarray([[1,0,0,0],[0,1,0,0],[1,1,0,0],[1,0,1,0],[1,1,1,0],[1,1,1,1],[0,0,0,1]],bool)
LEADS=np.asarray([2,6,12],'i4');WIDTHS=[5,5,10,10];F=30;OUTPUT=10
@dataclass
class Record:
    key:str;source:str;person:int;obj:str;role:str;v:np.ndarray;info:dict
    @property
    def domain(self):return DOMAINS[self.source]
    def times(self):return np.arange(9,len(self.v),5,dtype='i4')
def source_records(source,role,include_soft=False,partial=False):
    filename=H/'source'/('REACH-VERIFIED.json' if source=='reach' else INDEX[source]+'-STREAMS.json')
    if filename.exists():rows=read(filename)['records']
    elif partial:rows=[read(p) for p in sorted((H/'source/records'/source).glob('*.json'))]
    else:raise FileNotFoundError(filename)
    results=[]
    for row in rows:
        if role and row['role']!=role:continue
        if source=='brml' and row['object']=='soft ellipsoid' and not include_soft:continue
        path=CACHE/'streams'/row.get('stream_folder',source)/(row['key']+'.npz')
        if sha(path)!=row['sha256']:raise ValueError('Prepared stream changed')
        with np.load(path,allow_pickle=False) as z:
            v=z['values'];clk=z['clock_ms']
            if v.shape!=(row['bins'],30) or not np.array_equal(clk,50*(np.arange(len(v))+1)):raise ValueError(row['key'])
        if source=='reach' and np.isfinite(v[:,8]).any():raise ValueError('A known malfunctioning ring tactile channel entered a qualified stream')
        if len(v)>9:results.append(Record(row['key'],source,int(row['person']),row['object'],row['role'],v,row))
    return results
def all_records(role,sources=SOURCES,include_soft=False):return [r for source in sources for r in source_records(source,role,include_soft)]
def centers(records):
    result={}
    for source in SOURCES:
        part=[r for r in records if r.source==source]
        if not part:continue
        # Uniform per record up to 64 evenly spread input times, no oversampling of long trials.
        a=np.concatenate([r.v[np.unique(np.linspace(0,len(r.v)-1,min(64,len(r.v)),dtype=int))] for r in part])
        centers=[];scales=[];available=[]
        for j in range(F):
            q=a[:,j];q=q[np.isfinite(q)]
            if q.size:
                lo,mid,hi=np.percentile(q,[10,50,90]);available.append(True);centers.append(float(mid));scales.append(float(max(hi-lo,np.std(q)*.3,1e-5)))
            else:available.append(False);centers.append(0.);scales.append(1.)
        result[source]={'center':centers,'scale':scales,'present_in_training':available}
    return result
def zscore(v,settings,source):
    spec=settings['brml' if source=='gala' else source]
    out=((np.asarray(v,'f4')-np.asarray(spec['center'],'f4'))/np.asarray(spec['scale'],'f4')).astype('f4')
    if source=='reach':out[...,8]=np.nan
    return out
def observation(z,idx,mode):
    ix=np.asarray(idx)[:,None]+np.arange(-8,1)
    if len(ix) and (ix.min()<0 or ix.max()>=len(z)):raise ValueError('Observation requires nine available samples')
    return make_features(z[ix],mode)
def make_features(history,mode):
    mode=np.broadcast_to(mode,(len(history),));flags=np.repeat(USE[mode],WIDTHS,axis=1)[:,None,:]
    q=np.where(flags,history,np.nan);present=np.isfinite(q[:,1:])
    first=q[:,1:];latest=q[:,-1:];relative=first-latest;step=first-q[:,:-1]
    clean=lambda a:np.clip(np.nan_to_num(a,nan=0,posinf=0,neginf=0),-8,8).astype('f4')
    return np.concatenate([clean(first),clean(relative),clean(step),present.astype('f4')],axis=2)
def baseline(x,horizon=None):
    # Missing target inputs have normalized baseline zero (the fitting median), even if another source was recorded.
    last=x[:,-1,:OUTPUT];recent=(x[:,-1,:OUTPUT]-x[:,-3,:OUTPUT])*.5
    valid=x[:,-1,3*F:3*F+OUTPUT]*x[:,-3,3*F:3*F+OUTPUT]
    return (last[:,None,:]+recent[:,None,:]*valid[:,None,:]*np.array([1.2,2.4,2.4],'f4')[None,:,None]).astype('f4')
def targets(z,ids):
    t=ids[:,None]+LEADS;ok=t<len(z)
    return np.where(ok[:,:,None],z[np.minimum(t,len(z)-1),:OUTPUT],np.nan).astype('f4')
def support(source,mode):return mode!='muscle' or source=='reach'

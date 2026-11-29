"""20 Hz observation streams from the original calibrated acquisition, with explicit missing modalities."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from time import monotonic
from zipfile import ZipFile
import argparse,gc,os,re,sys
import numpy as np
from scipy.io import loadmat
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from protocol import H,CACHE,read,sha
# Exactly the twelve calibrated flexion labels used in the current public model.
JOINTS=read(H/'source/GAINS.json')['published_angle_labels']
G=read(H/'source/GAINS.json');GAUGES=G['gauge_zero_based'];GAINS=np.asarray(G['degrees_per_gauge_count'])
FIELDS=['subject','exercise','emg','acc','force','forcecal','glove','stimulus','repetition','frequency','inclin']
CAL_FIELDS=['subject','exercise','glove','angles','order_of_angles','stimulus','repetition']

def members(path):
    with ZipFile(path) as z:
        items={}
        for e in z.infolist():
            n=e.filename
            if not n.endswith('.mat') or any(p.startswith('.') or p=='__MACOSX' for p in Path(n).parts):continue
            m=re.search(r'(?:^|_)E(\d+)(?:_|\.)',Path(n).name,re.I)
            if m:
                k=int(m[1])
                if k in items:raise ValueError('Duplicate exercise')
                items[k]=n
        return items

def matlab(p,n,fields):
    with ZipFile(p) as z:
        plain=z.read(n)
        h=sha256(plain).hexdigest()
        d=loadmat(BytesIO(plain),variable_names=fields,simplify_cells=True)
    return d,h

def same(a,b):
    if a.shape!=b.shape:return False
    return all(np.array_equal(a[i:i+32768],b[i:i+32768],equal_nan=True) for i in range(0,len(a),32768))

def avg(a,w,square=False):
    """Trailing non-overlapping bins. A missing native reading leaves its element unavailable."""
    n=len(a)//w;out=np.empty((n,a.shape[1]),'f4')
    for i in range(0,n,512):
        j=min(i+512,n);values=np.asarray(a[i*w:j*w],dtype='f8').reshape(j-i,w,-1)
        if square:np.square(values,out=values)
        m=values.mean(1,dtype='f8')
        out[i:j]=np.sqrt(m) if square else m
    return out

def cal_order(d):
    labels=[str(v).split(':')[-1] for v in np.ravel(d['order_of_angles'])]
    ix=[labels.index(n) for n in JOINTS]
    if len(set(ix))!=12:raise ValueError('Duplicate calibrated flexion channels')
    return ix

def exercise(db,who,ex,src,native_member,cal,cal_member):
    clock={1:100,5:200,2:2000}[db];w=clock//20
    raw,rawhash=matlab(src,native_member,FIELDS)
    expected=(ex-1 if db==5 else ex)
    if int(raw['exercise'])!=expected:raise ValueError(f'Different source exercise for {db}/{who}/{ex}')
    sid=int(raw['subject'])
    if db!=5 and sid!=who:raise ValueError('Source subject differs from archive participant')
    if raw.get('frequency') is not None and int(raw['frequency'])!=clock:raise ValueError('Archive sampling grid differs')
    emg=np.asarray(raw['emg']);stim=np.asarray(raw['stimulus']).ravel();rep=np.asarray(raw['repetition']).ravel()
    nt=len(stim)//w
    if len(emg)!=len(stim) or len(rep)!=len(stim) or emg.shape[1]!={1:10,5:16,2:12}[db]:raise ValueError('Synchronized measurement dimensions differ')
    muscle=avg(emg,w,square=True);del emg
    acc=np.asarray(raw['acc']) if 'acc' in raw else None
    if acc is not None:
        if acc.ndim!=2 or len(acc)!=len(stim) or acc.shape[1]%3:raise ValueError('Unrecognized inertial axes')
        inertial=avg(acc,w)
    else:inertial=np.empty((nt,0),'f4')
    is_force=db==2 and ex==3
    physical=np.full((nt,18),np.nan,'f4');calibration=None;chash=None;aligned=None;src_angle='';force_span=None
    if is_force:
        f=np.asarray(raw['force']);c=np.asarray(raw['forcecal'],dtype=float)
        if f.shape!=(len(stim),6) or c.shape!=(2,6):raise ValueError('Unexpected force configuration')
        force_span=c[1]-c[0];valid=np.isfinite(force_span)&(np.abs(force_span)>1.e-10)
        normalized=np.full((nt,6),np.nan,'f4');normalized[:,valid]=100*(avg(f,w)[:,valid]-c[0,valid])/force_span[valid]
        physical[:,12:]=normalized;calibration=c.tolist()
        src_angle='The force exercise has no synchronized glove: target is percentage points of the source rest-to-maximum force span.'
    elif db==1:
        if raw['glove'].shape!=(len(stim),22):raise ValueError('Missing native glove')
        physical[:,:12]=avg(np.asarray(raw['glove'])[:,GAUGES],w)*GAINS
        src_angle='Fixed source-specific gain; only angle changes and relative histories enter the unprompted study.'
    else:
        reference,chash=matlab(cal,cal_member,CAL_FIELDS)
        for name in ('glove','stimulus','repetition'):
            if not same(np.asarray(raw[name]),np.asarray(reference[name])):raise ValueError('Unavailable original clock alignment for '+name)
        aligned=True
        if reference['angles'].shape!=(len(stim),22):raise ValueError('Unexpected calibration dimensions')
        idx=cal_order(reference)
        physical[:,:12]=avg(np.asarray(reference['angles'])[:,idx],w)
        src_angle='Published calibrated 12 joint angles. All original gauges, stimuli and repetitions verified at every source sample.'
        del reference
    endpoint=(np.arange(nt,dtype='i4')+1)*w-1
    target=CACHE/'streams'/str(db)/f'{who:02d}-{ex}.npz';target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_suffix('.partial.npz')
    # Stimulus and repetition are retained for post hoc domain/coverage descriptions and optional cue controls.
    np.savez_compressed(temp,endpoint=endpoint,values=physical,muscle=muscle,inertial=inertial,
                        stimulus=stim[endpoint].astype('i2'),repetition=rep[endpoint].astype('i2'))
    temp.replace(target)
    return {'db':db,'person':who,'mat_subject':sid,'exercise':ex,'kind':'force' if is_force else 'motion','n_source':len(stim),'bins':nt,
            'rate':clock,'bin_native_samples':w,'dropped_last_partial':len(stim)%w,'muscle_channels':muscle.shape[1],
            'inertial_channels':inertial.shape[1],'source_member':native_member,'source_member_sha256':rawhash,
            'calibrated_member':cal_member,'calibrated_member_sha256':chash,'same_glove_stimulus_repetition':aligned,
            'units':src_angle,'forcecal':calibration,'stream_sha256':sha(target),'compressed_bytes':target.stat().st_size}

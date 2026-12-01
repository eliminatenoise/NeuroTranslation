"""Read movement-cue EEG without using samples beyond the end of a forecast window."""
from pathlib import Path
import re

import numpy as np
from scipy.signal import butter, sosfilt

COMMON = 'Fz FC3 FC1 FCz FC2 FC4 C5 C3 C1 Cz C2 C4 C6 CP3 CP1 CPz CP2 CP4 P1 Pz P2 POz'.split()
BANDS = ((4,8),(8,13),(13,20),(20,30),(30,40))
COV_BANDS = (1,2,3)
CENTRAL = [s for s in COMMON if s.startswith(('C','FC'))]
OUTER = 'Fp1 Fpz Fp2 AF7 AF3 AFz AF4 AF8 PO7 PO3 POz PO4 PO8 O1 Oz O2 Iz'.split()
BIN_ENDS = np.arange(-1.5,3.01,.5)
HORIZONS = (1,2,3)


def edf(path):
    """Read the simultaneous signals and EDF+ time annotations directly from the same file."""
    blob = Path(path).read_bytes()
    nsignals = int(blob[252:256])
    duration = float(blob[244:252])
    nrecords = int(blob[236:244])
    header = int(blob[184:192])
    aux = blob[192:236].decode().strip()
    if aux != 'EDF+C' or nrecords <= 0:
        raise ValueError(f'Unsupported record schedule {aux!r}, {nrecords}')
    offset=256; fields=[]
    for size in (16,80,8,8,8,8,8,80,8,32):
        fields.append([blob[k:k+size].decode('ascii').strip() for k in range(offset,offset+nsignals*size,size)])
        offset += nsignals*size
    names,_,units,physlo,physhi,diglo,dighi,_,sizes,_=fields
    samples=np.asarray(sizes,int)
    if offset!=header or len(blob)!=header+2*nrecords*samples.sum():raise ValueError('Header or data size mismatch')
    if names[-1]!='EDF Annotations' or len(names)!=65 or len(set(samples[:-1]))!=1:raise ValueError('Unexpected signal layout')
    if set(units[:-1])!={'uV'}:raise ValueError('Unexpected voltage units')
    data=np.frombuffer(blob,dtype='<i2',offset=header).reshape(nrecords,-1)
    x=data[:,:-samples[-1]].reshape(nrecords,64,samples[0]).transpose(0,2,1).reshape(-1,64).astype('f4')
    low=np.asarray(physlo[:-1],float); scale=(np.asarray(physhi[:-1],float)-low)/(np.asarray(dighi[:-1],float)-np.asarray(diglo[:-1],float))
    x=x*scale.astype('f4')+(low-scale*np.asarray(diglo[:-1],float)).astype('f4')
    events=[]
    for record,row in enumerate(data[:,-samples[-1]:]):
        tals=[v for v in row.tobytes().split(b'\0') if v]
        if not tals or abs(float(tals[0].split(b'\x14')[0])-record*duration)>1.e-5:raise ValueError('Noncontiguous EDF+ clock')
        for tal in tals:
            timing,*labels=tal.split(b'\x14')
            for label in labels:
                if label not in (b'T0',b'T1',b'T2'):continue
                onset,span=timing.split(b'\x15')
                events.append((float(onset),float(span),label.decode()))
    labels=[v.rstrip('.').lower() for v in names[:-1]]
    if len(set(labels))!=64:raise ValueError('Duplicate scalp site')
    return x,float(samples[0]/duration),labels,events


def trials_from_edf(events):
    trials=[];prior=None
    for onset,span,label in events:
        if label in ('T1','T2'):
            rest=prior is not None and prior[2]=='T0' and prior[0]<=onset-2+.011 and prior[0]+prior[1]>=onset-.011
            trials.append({'onset':onset,'duration':span,'y':int(label=='T2'),'rest':bool(rest),'artifact':False})
        prior=(onset,span,label)
    return trials


def montage_features(x,fs,events,covariance=True):
    """Output physical-unit log band powers, per-horizon validity and optional band covariances."""
    x=np.asarray(x,dtype=np.float32)
    if not np.isfinite(fs) or fs<=80 or len(events)==0:raise ValueError('Missing trial or unusable sample rate')
    n,e=x.shape;ne=len(events)
    valid=np.isfinite(x).all(1)
    stops=np.flatnonzero(np.diff(np.r_[False,valid,False].astype(int))).reshape(-1,2)
    segment=np.full(n,-1,int)
    for start,end in stops:segment[start:end]=start
    starts=np.array([int(round(t['onset']*fs)) for t in events],int)
    valid_bins=np.zeros((ne,len(BIN_ENDS)),bool)
    lengths=np.array([t['duration'] for t in events])
    boundaries=np.rint((np.arange(-2,3.01,.5)[None,:]*fs)).astype(int)+starts[:,None]
    for i,event in enumerate(events):
        for k,end_time in enumerate(BIN_ENDS):
            a,b=boundaries[i,k:k+2]
            if (not event['rest'] or a<0 or b<=a or b>n or segment[a]<0 or segment[a]!=segment[b-1]
                or a-segment[a]<round(.5*fs) or end_time>lengths[i]+.002):continue
            valid_bins[i,k]=True
    x=x-x.mean(1,keepdims=True)
    power=np.full((ne,len(BIN_ENDS),e,len(BANDS)),np.nan,np.float32)
    tri=np.triu_indices(e)
    cov=np.full((ne,4,len(COV_BANDS),len(tri[0])),np.nan,np.float32) if covariance else None
    for ib,(low,high) in enumerate(BANDS):
        coeff=butter(3,(low,high),btype='bandpass',fs=fs,output='sos')
        band=np.empty((n,e),np.float64)
        for start,end in stops:
            band[start:end]=sosfilt(coeff,x[start:end],axis=0)
        for i in range(ne):
            for k in np.flatnonzero(valid_bins[i]):
                a,b=boundaries[i,k:k+2];block=band[a:b]
                power[i,k,:,ib]=np.log(np.maximum((block*block).mean(0),1.e-9))
            if cov is None or ib not in COV_BANDS:continue
            for h,(u,v) in enumerate(((0,4),(4,6),(4,8),(4,10))):
                if not valid_bins[i,u:v].all():continue
                block=band[boundaries[i,u]:boundaries[i,v]]
                centered=block-block.mean(0)
                matrix=centered.T@centered
                if np.trace(matrix)>0:
                    cov[i,h,COV_BANDS.index(ib)]=(matrix/np.trace(matrix))[tri]
    return power,cov,valid_bins


def physionet_file(path):
    patient,run=map(int,re.fullmatch(r'S(\d+)R(\d+)\.edf',Path(path).name).groups())
    if not 3<=run<=14:raise ValueError('Choose a PhysioNet movement or imagery task run from 3 through 14.')
    x,fs,labels,events=edf(path)
    pos=(run-3)%4
    trials=trials_from_edf(events)
    common,cov,keep=montage_features(x[:,[labels.index(n.lower()) for n in COMMON]],fs,trials)
    full,_,keep64=montage_features(x,fs,trials,False)
    outer,_,keep_outer=montage_features(x[:,[labels.index(n.lower()) for n in OUTER]],fs,trials,False)
    central,_,keep_central=montage_features(x[:,[labels.index(n.lower()) for n in CENTRAL]],fs,trials,False)
    if not np.array_equal(keep,keep64):raise ValueError('Unmatched full and shared montage masks')
    n=len(trials)
    if not (np.array_equal(keep,keep_outer) and np.array_equal(keep,keep_central)):raise ValueError('Unmatched sensor-subset masks')
    return {'common':common,'full':full,'outer':outer,'central':central,'cov':cov,'valid':keep,'family':np.full(n,pos//2,np.int8),
        'imagery':np.full(n,pos%2,np.int8),'repeat':np.full(n,(run-3)//4,np.int8),'person':np.full(n,patient,np.int16),
        'run':np.full(n,run,np.int8),'onset':np.array([v['onset'] for v in trials]),'duration':np.array([v['duration'] for v in trials]),
        'y':np.asarray([v['y'] for v in trials],np.int8),'artifact':np.zeros(n,bool)}, {'sample_rate':fs,'samples':len(x),'events':len(events),'trials':n,'labels':labels}


def graz_file(path):
    from scipy.io import loadmat
    patient,session=re.fullmatch(r'A(\d+)([ET])\.mat',Path(path).name).groups()
    rows=loadmat(path,simplify_cells=True)['data']
    outputs=[];meta=[];lengths=[]
    for index,run in enumerate(rows):
        positions=np.atleast_1d(run['trial']).astype(int)
        if len(positions)==0:continue
        x=np.asarray(run['X'])
        if x.ndim!=2 or x.shape[1]!=25:raise ValueError('Expected 22 EEG electrodes and three eye channels')
        fs=float(run['fs']);raw=np.atleast_1d(run['y']).astype(int);flags=np.atleast_1d(run['artifacts']).astype(bool)
        classes=[str(v).strip().lower() for v in np.atleast_1d(run['classes'])]
        if len(raw)!=len(positions) or len(flags)!=len(positions) or len(classes)!=4:raise ValueError('Trial annotations do not align')
        which=[j for j,k in enumerate(raw) if classes[k-1] in ('left hand','right hand')]
        trials=[{'onset':(positions[j]-1)/fs+2.,'duration':4.,'y':int(classes[raw[j]-1]=='right hand'),'rest':True,'artifact':bool(flags[j])} for j in which]
        if not trials:continue
        common,cov,keep=montage_features(x[:,:22],fs,trials)
        n=len(trials)
        # The two public sessions are ordered T then E, each with six cue runs.
        d={'common':common,'cov':cov,'valid':keep,'family':np.zeros(n,np.int8),'imagery':np.ones(n,np.int8),
           'repeat':np.full(n,int(session=='E'),np.int8),'person':np.full(n,int(patient),np.int16),
           'run':np.full(n,index,np.int8),'onset':np.array([v['onset'] for v in trials]),'duration':np.full(n,4.),
           'y':np.asarray([v['y'] for v in trials],np.int8),'artifact':np.asarray([v['artifact'] for v in trials])}
        outputs.append(d);meta.append({'run':index,'samples':len(x),'rate':fs,'all_trials':len(raw),'hand_trials':n,'class_order':classes,'artifact_hand_trials':int(d['artifact'].sum())});lengths.append(n)
    if not outputs:raise ValueError('No eligible hand tasks in '+str(path))
    return {k:np.concatenate([v[k] for v in outputs]) for k in outputs[0]},meta

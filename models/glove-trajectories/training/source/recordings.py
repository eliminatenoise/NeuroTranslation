"""Read synchronized NinaPro forearm and glove measurements on their original released clock."""
from pathlib import Path
from io import BytesIO
import re
from zipfile import ZipFile
import numpy as np
from scipy.io import loadmat

JOINTS=[digit+' '+joint for digit in ('index','middle','ring','little') for joint in ('MCP','PIP','DIP')]
GAUGE=np.array([4,5,6,8,9,10,12,13,14,16,17,18])
PIP=np.array([1,4,7,10])
LEADS=(.10,.30,.60)
CUES=['Raise the thumb','Extend index and middle fingers','Curl ring and little fingers, thumb extended','Move the thumb toward the base of the little finger','Spread the fingers','Make a fist','Point with the index finger','Bring the straight fingers together',
      'Turn the palm up about the middle finger','Turn the palm down about the middle finger','Turn the palm up about the little finger','Turn the palm down about the little finger','Bend the wrist forward','Extend the wrist','Tilt the wrist toward the thumb','Tilt the wrist toward the little finger','Extend the wrist with a closed hand',
      'Grip a large cylinder','Grip a narrow cylinder','Form a hook grasp','Grasp with the index finger straight','Wrap around a medium cylinder','Use a ring grasp','Use a four-finger prismatic grasp','Grip a stick','Hold a pen in a tripod grip','Grasp a sphere with the whole hand','Grasp a sphere with three fingers','Precision grip on a sphere','Use a tripod grasp','Pinch a prism','Use a fingertip pinch','Use a four-point grasp','Use a side pinch','Grasp with parallel straight fingers','Use an extended-finger grasp','Power grip a disk','Open a bottle with a tripod grasp','Turn a screwdriver','Hold a cutting utensil with the index extended']
PHASES=('cue +0.25 s','cue +0.50 s','cue +1.00 s','cue +2.00 s','release +0.00 s','release +0.50 s','release +1.00 s')
def exercises(path):
    matches={}
    with ZipFile(path) as z:
        for n in z.namelist():
            if not n.endswith('.mat') or any(q.startswith('.') or q=='__MACOSX' for q in Path(n).parts):continue
            m=re.search(r'(?:^|_)E([23])(?:_|\.mat$)',Path(n).name,re.I)
            if not m:continue
            ex=int(m[1])
            if ex in matches:raise ValueError('Ambiguous exercise file')
            matches[ex]=n
    if set(matches)!={2,3}:raise ValueError('Both B and C recordings are required.')
    return matches
def arrayfrom(path,member,fields):
    with ZipFile(path) as z:return loadmat(BytesIO(z.read(member)),simplify_cells=True,variable_names=fields)
def cue_events(stimulus,repetition):
    stim=np.asarray(stimulus).ravel();rep=np.asarray(repetition).ravel()
    if len(stim)!=len(rep) or np.any(stim<0):raise ValueError('Invalid original stimulus stream')
    starts=np.flatnonzero((stim!=0)&np.r_[True,stim[1:]!=stim[:-1]])
    ends=np.flatnonzero((stim!=0)&np.r_[stim[1:]!=stim[:-1],True])+1
    if len(starts)!=len(ends) or np.any(ends<=starts):raise ValueError('Incomplete stimulus clock')
    rows=[]
    for number,(a,b) in enumerate(zip(starts,ends,strict=True)):
        values,counts=np.unique(rep[a:b][rep[a:b]>0],return_counts=True)
        if len(values)>1:raise ValueError('Several repetition indices inside one cue')
        rows.append((number,int(a),int(b),int(stim[a]),int(values[0]) if len(values) else -1))
    return rows
def means(signal,ends,width):
    # Endpoints include the sample at the issue time. No interpolation across the issue.
    a=np.asarray(signal,float);seen=np.isfinite(a);v=np.where(seen,a,0)
    total=np.vstack((np.zeros((1,a.shape[1])),np.cumsum(v,axis=0,dtype=float)))
    count=np.vstack((np.zeros((1,a.shape[1]),int),np.cumsum(seen,axis=0,dtype=np.int32)))
    e=np.asarray(ends,dtype=int)+1;b=e-width;valid=(b>=0)&(e<=len(a));i=e.clip(0,len(a));j=b.clip(0,len(a))
    supported=valid[...,None]&(count[i]-count[j]==width)
    return np.where(supported,(total[i]-total[j])/width,np.nan)
def recording(data,person,ex,db,gain,calibrated=None):
    fs={1:100,5:200}[db];width=fs//20
    glove=np.asarray(data['glove']);emg=np.asarray(data['emg'])
    stim=np.ravel(data['stimulus']);rep=np.ravel(data['repetition']);n=len(stim)
    if (glove.shape!=(n,22) or emg.shape!=(n,10 if db==1 else 16) or int(data['exercise'])!=(ex if db==1 else ex-1)
        or (db==1 and int(data['subject'])!=person)):
        raise ValueError('Recorded channels, subject, or exercise differ.')
    # Only fixed gains operate on model inputs. The participant's flat-hand offset is unnecessary for changes.
    if db==5 and calibrated is None:raise ValueError('Supply the aligned DB9 physical angle observations for DB5.')
    angles=(glove[:,GAUGE].astype(float)*np.asarray(gain) if calibrated is None else np.asarray(calibrated,dtype=float))
    if angles.shape!=(n,12):raise ValueError('The angular measurements must use the same recording clock.')
    cue=cue_events(stim,rep);keys=[];restends=[];nexts=[]
    for trial,on,off,task,repeat in cue:
        if not 1<=task<=(17 if ex==2 else 23):raise ValueError('Unexpected task code')
        next_on=cue[trial+1][1] if trial+1<len(cue) else n
        cueid=task-1+(17 if ex==3 else 0)
        for phase,delay in enumerate((.25,.5,1.,2.,0.,.5,1.)):
            t=(on if phase<4 else off)+round(delay*fs)
            good=(t<off if phase<4 else t<next_on)
            if not good or t>=n or t-9*width+1<0 or on-fs<0:continue
            # Baseline must be genuinely before this cue and in a recorded rest.
            if np.any(stim[on-fs:on-round(.1*fs)]!=0):continue
            keys.append((person,ex,trial,repeat,cueid,phase,on,off,t));restends.append(on-round(.1*fs)-1);nexts.append(next_on)
    if not keys:raise ValueError('No eligible cue intervals.')
    key=np.asarray(keys,dtype=np.int32);t=key[:,8];r=np.asarray(restends);nexts=np.asarray(nexts)
    past=t[:,None]+np.arange(-8,1)*width
    a=means(angles,past,width);rsteps=r[:,None]+np.arange(-17,1)*width
    # Evaluate a trial's repeated baseline once. Also keep the original group-specific amplitude units separate.
    unique,reverse=np.unique(r,return_inverse=True)
    rest_grid=unique[:,None]+np.arange(-17,1)*width
    qrest=np.nanmedian(means(angles,rest_grid,width),axis=1)[reverse]
    power=np.square(emg.astype(float));rest_rms=np.sqrt(np.maximum(means(power,rest_grid,width),0))
    mu=np.nanmedian(rest_rms,axis=1)[reverse]
    floor=np.maximum(np.nanquantile(rest_rms,.75,axis=(1,2))*.25,.001 if db==1 else 1.)[reverse,None]
    actual=np.sqrt(np.maximum(means(power,past[:,1:],width),0))
    ratio=np.log((actual+floor[:,None,:])/(mu[:,None,:]+floor[:,None,:]))
    energy=np.full((len(t),8,16),np.nan,np.float32);energy[:,:,:emg.shape[1]]=ratio
    y=means(angles,t[:,None]+np.rint(np.array(LEADS)*fs).astype(int),width)-a[:,-1:, :]
    crossed=(t[:,None]+np.rint(np.array(LEADS)*fs).astype(int)>=nexts[:,None])&(nexts[:,None]<n)
    return {'key':key,'pose':(a[:,1:]-qrest[:,None,:]).astype('f4'),'step':np.diff(a,axis=1).astype('f4'),'emg':energy,
            'y':y.astype('f4'),'crossed':crossed,'source':np.full(len(t),db,'i1')}, {'rate':fs,'samples':n,'channels':emg.shape[1],'archive_participant':person,'mat_subject':int(data['subject']),'mat_exercise':int(data['exercise']),
            'active_cues':len(cue),'scheduled':7*len(cue),'issued_with_time_and_rest':len(t),'first_onset_sample':int(cue[0][1])}

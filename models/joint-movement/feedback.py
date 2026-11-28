"""Update a forecast using errors that the selected sensors can already measure."""
import numpy as np


def current_measurements(d, data, mean, sd):
    n, width = len(data['time']), len(mean)
    physical = np.full((n,width),np.nan,np.float32)
    if d<3:
        physical[:,:18] = data['last'][:,:18]
        if d==2:
            physical[:,18] = data['last'][:,18]
            physical[:,19:22] = data['last'][:,19:22]*2.5
        else:
            physical[:,22:] = data['events']
    else:
        physical[:,:8] = data['last']
        physical[:,8:] = data['events']
    present = np.isfinite(physical)
    normalized = np.where(present, (physical-mean)/sd, 0.).astype(np.float32)
    stationary = np.zeros((n,width),np.float32)
    if d==2:
        stationary[:,19:22]=-mean[19:22]/sd[19:22]
    return normalized,present,stationary


def physical_bounds(d, prediction, mean, sd):
    p=prediction.copy()
    if d!=2:
        k=22 if d<2 else 8
        p[:,k:]=np.maximum(p[:,k:],-mean[k:]/sd[k:])
        if d==4:
            p[:,10:12]=np.minimum(p[:,10:12],(1-mean[10:12])/sd[10:12])
    return p


def correct(d, mode, prediction, data, mean, sd, gains):
    p=physical_bounds(d,prediction,mean,sd)
    count,width=p.shape
    times,trials=data['time'],data['trial']
    value=p.copy()
    streams=[]
    if d<3:
        if mode!='neural':
            body_width=19 if d==2 else 18
            streams.append((slice(0,body_width),.10,data['last'][:,:body_width]))
        if d!=2 and mode!='body':
            streams.append((slice(22,86),.20,data['delayed_events']))
    else:
        if mode!='neural': streams.append((slice(0,8),.04,data['last']))
        if mode!='body': streams.append((slice(8,width),.04,data['events']))
    for bins,delay,observed in streams:
        prev=np.clip(np.searchsorted(times,times-delay-1e-7),0,count-1)
        match=(abs(times[prev]-(times-delay))<1e-6)&(trials[prev]==trials)&(prev<np.arange(count))
        raw=(observed-mean[bins])/sd[bins]
        err=np.clip(raw-p[prev,bins],-8.,8.).astype(float)
        for j in range(err.shape[1]):
            good=np.flatnonzero(match&np.isfinite(raw[:,j]))
            if not len(good): continue
            k=0
            fast=slow=abs_avg=shift=0.
            for i in range(count):
                if k<len(good) and i==good[k]:
                    e=err[i,j]
                    if k==0:
                        fast=slow=e
                        abs_avg=abs(e)
                    else:
                        fast+=.25*(e-fast)
                        slow+=(e-slow)/32
                        abs_avg+=.125*(abs(e)-abs_avg)
                    k+=1
                    f=fast*k/(k+3);s=slow*k/(k+12)
                    feats=np.asarray([f,s,f*(fast*slow>0),s*min(abs(slow)/(abs_avg+.25),1.)],np.float32)
                    shift=feats@gains
                value[i,bins.start+j]+=shift
    return value

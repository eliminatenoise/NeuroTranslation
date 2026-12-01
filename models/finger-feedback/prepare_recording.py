"""Convert an original EMG-FK FIF recording into 50 ms frames and interpolation flags."""
import argparse
from pathlib import Path
import numpy as np
import mne
FRAME=25


def prepare(file):
    r=mne.io.read_raw_fif(file,preload=False,verbose="ERROR")
    if r.info["sfreq"]!=500:raise ValueError("Expected 500 Hz")
    names=[f"EMG {i}" for i in range(1,9)]+[f"{n} {i}" for n in ("Gyroscope","Accelerometer") for i in range(1,4)]+[f"Angle {i}" for i in range(1,16)]
    if r.ch_names!=names:raise ValueError(r.ch_names)
    count=r.n_times//FRAME
    raw=r.get_data(stop=count*FRAME).T
    q=raw[:,14:];valid=np.isfinite(q).all(1)&(q.min(1)>=-.01)&(q.max(1)<=180.01)&(q.max(1)>.01)
    peak=np.zeros(len(q),bool)
    peak[1:-1]=(np.max(np.abs(np.diff(q,n=2,axis=0)),axis=1)>.002)&valid[1:-1]&valid[:-2]&valid[2:]
    ends=np.arange(FRAME-1,len(raw),FRAME)
    count_peak=np.r_[0,np.cumsum(peak)]
    guard=(count_peak[np.minimum(len(raw),ends+50)]-count_peak[ends+1])>0
    qout=np.where(valid[ends,None],np.clip(180.-q[ends],0,180),0).astype("f4")
    baseline=raw[:4000,:14];mu=np.mean(baseline,axis=0);scale=np.std(baseline,axis=0)
    usable=np.isfinite(mu)&np.isfinite(scale)&(scale>1e-12)
    norm=((raw[:,:14]-np.where(usable,mu,0))/np.where(usable,scale,1)).reshape(count,FRAME,14)
    finite=np.isfinite(norm).all(1);usable_frames=finite&usable
    wave=np.where(np.isfinite(norm),norm,0.)
    emask=usable_frames[:,:8]&(np.ptp(wave[:,:,:8],axis=1)>0)
    voltage=np.sqrt(np.mean(wave[:,:,:8]**2,axis=1))
    erms=np.where(emask,np.log1p(voltage),0.).astype("f4")
    if not emask.any(1).all():
        # The empty row is masked below. Set a temporary zero solely to avoid undefined quantiles.
        missing=~emask.any(1)
    else:missing=np.zeros(count,bool)
    amp=np.where(emask,voltage,np.nan);amp[missing]=0.
    qs=np.log1p(np.nanquantile(amp,[0,.25,.5,.75,1.],axis=1).T)
    stat=np.column_stack((qs,np.nanmean(np.log1p(amp),axis=1),np.nanstd(np.log1p(amp),axis=1),emask.mean(1))).astype("f4")
    stat[missing]=0
    inertial=np.concatenate((wave[:,:,8:].mean(1),np.log1p(np.sqrt(np.mean(wave[:,:,8:]**2,axis=1)))),axis=1)
    imask=usable_frames[:,8:].all(1);inertial=np.where(imask[:,None],inertial,0).astype("f4")
    frames=np.column_stack((qout,stat,erms,inertial,valid[ends],stat[:,-1]>.5,imask)).astype("f4")
    return frames,guard


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    frames,eligible=prepare(args.input)
    with args.output.open("xb") as output:
        np.savez_compressed(output,frames=frames,eligible=eligible)

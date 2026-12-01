"""Validate timestamps and released calibration, then keep source-separated training and answer packets."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
import sys
import os
import numpy as np
from calibration import columns
from recordings import exercises,arrayfrom,recording,cue_events,GAUGE
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from protocol import H,CACHE,read,save,sha
def validate(raw,cal,db,gain):
    ix=columns(cal);q=cal['glove'][:,GAUGE].astype(float);angles=cal['angles'][:,ix].astype(float)
    diff=angles-q*gain
    with np.errstate(invalid='ignore'):
        offset=np.nanmedian(diff,axis=0);error=np.abs(diff-offset)
    maximum=[float(np.nanmax(v)) if np.isfinite(v).any() else None for v in error.T]
    if db==1 and any(v is not None and v>.1 for v in maximum):
        raise ValueError(f'Published angle changes differ from the declared affine calibration: {maximum}')
    aligned=(len(raw['glove'])==len(cal['glove']) and np.array_equal(raw['glove'],cal['glove'],equal_nan=True)
             and np.array_equal(raw['stimulus'],cal['stimulus']) and np.array_equal(raw['repetition'],cal['repetition']))
    if db==5 and not aligned:raise ValueError('External original and calibration clocks are not exactly identical.')
    real=cue_events(raw['stimulus'],raw['repetition']);ref=cue_events(cal['stimulus'],cal['repetition'])
    keys={(e[3],e[4]):e[1:3] for e in real if e[4]>=0}
    matched=0;total=0;mismatch=[];matches=[]
    for _,a,b,c,r in ref:
        if (c,r) not in keys:continue
        start,end=keys[c,r];total+=1
        if end-start==b-a and np.array_equal(raw['glove'][start:end],cal['glove'][a:b],equal_nan=True):
            matched+=1;matches.append([c,r,int(start),int(a),int(b-a)])
        else:mismatch.append([c,r,int(end-start),int(b-a)])
    return {'source_rows':len(raw['glove']),'calibration_rows':len(cal['glove']),'published_events':len(ref),'matched_events':matched,'comparable_events':total,'different_events':mismatch,
            'whole_recording_identical_clock':bool(aligned),'DB1_gain_residual_degrees_for_audit':maximum,'offline_display_offset':[float(v) if np.isfinite(v) else None for v in offset],
            'clock_matches':matches,'alignment':'Matched original stimulus/repetition and exact native glove samples over each active segment. Model targets are computed on the native source clock from gauge changes. The offset is only a reference for plotting.'}
def one(job):
    db,person=job;g='db1-site' if db==1 else 'db5';c='angles'+str(db);records=read(H/'source/ACQUIRED.json')
    files={(r['group'],r['person']):r for r in records['files']};src=CACHE/'raw'/g/f'{person:02d}.zip';kin=CACHE/'raw'/c/f'{person:02d}.zip'
    assert sha(src)==files[g,person]['sha256'] and sha(kin)==files[c,person]['sha256']
    gain=np.array(read(H/'source/GAINS.json')['degrees_per_gauge_count'])
    target=CACHE/'packets'/str(db);target.mkdir(exist_ok=True,parents=True);rawfiles=exercises(src);calfiles=exercises(kin);allrows=[];receipts={}
    for ex in (2,3):
        raw=arrayfrom(src,rawfiles[ex],['subject','exercise','stimulus','repetition','glove','emg'])
        cal=arrayfrom(kin,calfiles[ex],['glove','angles','order_of_angles','stimulus','repetition'])
        audit=validate(raw,cal,db,gain)
        d,metadata=recording(raw,person,ex,db,gain,cal['angles'][:,columns(cal)] if db==5 else None);allrows.append(d)
        receipts[str(ex)]={'measurements':metadata,'calibration':audit,'original_member':rawfiles[ex],'calibrated_member':calfiles[ex]}
    data={k:np.concatenate([v[k] for v in allrows]) for k in allrows[0]}
    # Future answers are kept in their own file. The model's held predictor opens the past-only packet.
    a=target/f'{person:02d}-answers.npz';np.savez_compressed(a,key=data['key'],y=data.pop('y'),crossed=data.pop('crossed'))
    p=target/f'{person:02d}-past.npz';np.savez_compressed(p,**data)
    return {'source':db,'person':person,'raw_zip':sha(src),'calibrated_zip':sha(kin),'past':sha(p),'answers':sha(a),'rows':len(data['key']),'source_receipts':receipts}
if __name__=='__main__':
    jobs=[(d,s) for d,lim in ((1,27),(5,10)) for s in range(1,lim+1)]
    dst=H/'source/participants';dst.mkdir(exist_ok=True);rows=[];failures=[]
    with ProcessPoolExecutor(5) as pool:
        futures={pool.submit(one,j):j for j in jobs}
        for f in as_completed(futures):
            d,s=futures[f]
            try:r=f.result();save(dst/f'{d}-{s:02d}.json',r);rows.append({k:r[k] for k in ('source','person','past','answers','rows','raw_zip','calibrated_zip')})
            except Exception as e:failures.append({'source':d,'person':s,'error':repr(e)})
    save(H/'source/PACKETS.json',{'precision':'Time-indexed physical changes stored as FP32, computed in FP64. EMG uses source-specific moving RMS relative to the pre-cue reference. No per-person future angular offset enters prediction.','index':sorted(rows,key=lambda x:(x['source'],x['person'])),'failures':failures,'gains':sha(H/'source/GAINS.json'),'implementation':sha(Path(__file__).with_name('recordings.py'))})
    print(len(rows),failures,flush=True)

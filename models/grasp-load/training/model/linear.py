"""Fitting-only linear controls, and separate development selection of damping, penalties and weight."""
from collections import defaultdict
import argparse,sys,time
from pathlib import Path
import numpy as np
from data import H,CACHE,sha,read,save,SEED,SOURCES,MODE_NAMES,USE,LEADS,F,source_records,centers,zscore,observation,baseline,targets,support
from network import description
from train import stable,get_scales,useful_records
PENALTIES=[.2,2.,20.,200.]
def choose_times(r,limit):
    a=r.times()
    if limit is None or len(a)<=limit:return a
    rng=np.random.default_rng(stable('sample/'+r.source+'/'+r.key))
    return np.asarray([p[rng.integers(len(p))] for p in np.array_split(a,limit)],'i4')
def design(x,context):
    level=x[:,:,:F];dx=x[:,:,2*F:3*F];mr=x[:,:,3*F:]
    return np.column_stack([np.ones(len(x)),level[:,-1],dx[:,-1],dx[:,-3:].mean(1),dx.mean(1),
                            x[:,0,F:2*F],level[:,2]-2*level[:,4]+level[:,6],mr.mean(1),context]).astype('f8')
def physical(x,setting):
    last=x[:,-1,:10];seen=x[:,-1,3*F:3*F+10]
    out=np.repeat(last[:,None],3,axis=1)
    for h,lead in enumerate(LEADS):
        for k in [0,1]:
            win,damp=setting[h][k];ch=slice(5*k,5*k+5);back=x[:,-1-win,ch]
            ok=seen[:,ch]*x[:,-1-win,3*F+5*k:3*F+5*k+5]
            out[:,h,ch]+=(last[:,ch]-back)*ok*lead*damp/win
    return out.astype('f4')
def collect(records,source,mode,settings,each):
    res=[]
    for r in records:
        ids=choose_times(r,each);z=zscore(r.v,settings,source);x=observation(z,ids,MODE_NAMES.index(mode));y=targets(z,ids)
        c=np.broadcast_to(description(source,r.obj),(len(x),10));res.append((r,ids,x,y,c))
    return res
def means_by_record(rows):
    # One vector per recording. Equal trials within each object and equal objects within each person.
    po=defaultdict(list)
    for r,v in rows:po[r.person,r.obj].append(v)
    pp=defaultdict(list)
    with np.errstate(invalid='ignore'):
        for (p,_),v in po.items():pp[p].append(np.nanmean(v,axis=0))
        return {p:np.nanmean(v,axis=0) for p,v in pp.items()}
def trial_error(pred,y):
    diff=np.abs(pred-y)
    return np.stack([np.nanmean(diff[:,:,:5],axis=(0,2)),np.nanmean(diff[:,:,5:],axis=(0,2))],axis=-1)
def tune_velocity(dev):
    windows=[1,2,4,7];damps=[0.,.15,.3,.5,.75,1.]
    sels=[];pool=[]
    for win in windows:
        for damp in damps:
            config=[[[win,damp] for _ in range(2)] for _ in range(3)]
            es=[(r,trial_error(physical(x,config),y)) for r,_,x,y,_ in dev]
            a=np.nanmean(list(means_by_record(es).values()),axis=0)
            sels.append((win,damp));pool.append(a)
    scores=np.stack(pool);return [[list(sels[int(np.nanargmin(scores[:,h,k]))]) for k in (0,1)] for h in range(3)]
def pattern_weights(records):
    from collections import Counter
    trials=Counter((r.person,r.obj) for r,ids,*_ in records)
    objects=Counter(p for p,_ in trials)
    return [np.full(len(ids),1/(objects[r.person]*trials[r.person,r.obj]*len(ids))) for r,ids,*_ in records]
def ridge_many(mat,y,w):
    # Some coordinates are absent on one instrument. Fit only existing measured targets.
    z=y.reshape(len(y),-1);outputs=np.zeros((len(PENALTIES),mat.shape[1],z.shape[1]),'f8')
    masks={}
    for j in range(z.shape[1]):
        valid=np.isfinite(z[:,j])
        if valid.any():masks.setdefault(np.packbits(valid).tobytes(),(valid,[]))[1].append(j)
    for good,cols in masks.values():
        u=mat[good];ww=w[good]*len(u)/w[good].sum()
        gram=(u.T*ww)@u;cross=(u.T*ww)@z[np.ix_(good,cols)];diag=np.eye(gram.shape[0]);diag[0,0]=1.e-8
        for i,reg in enumerate(PENALTIES):outputs[i][:,cols]=np.linalg.solve(gram+reg*diag,cross)
    return outputs
def apply(coef,x,ctx):return (baseline(x)+(design(x,ctx)@coef).reshape(-1,3,10)).astype('f4')
def fit(source):
    out=H/'model/linear'/source;out.mkdir(parents=True,exist_ok=True)
    if (out/'FIT.json').exists():raise ValueError('Already fitted '+source)
    fit=useful_records(source,'fit');develop=useful_records(source,'development');settings={source:get_scales(source,fit)}
    # Stratified samples inside every record. Modes and candidates receive identical times.
    dv=collect(develop,source,'paired',settings,120);velocity=tune_velocity(dv);del dv
    selected={};arrays={}
    for mode in MODE_NAMES:
        if not support(source,mode):continue
        rows=collect(fit,source,mode,settings,96);dev=collect(develop,source,mode,settings,120)
        weights=pattern_weights(rows);x=[];y=[];w=[]
        # Paired copies with/without authoritative object descriptions use the same original data mass.
        for (r,ids,t,target,ctx),ww in zip(rows,weights):
            for actual in [np.zeros_like(ctx),ctx]:
                x.append(design(t,actual));y.append(target-baseline(t));w.append(ww*.5)
        bank=ridge_many(np.concatenate(x),np.concatenate(y),np.concatenate(w));del x,y,w,rows
        by_penalty={}
        for i,reg in enumerate(PENALTIES):
            e=[(r,trial_error(apply(bank[i],t,np.zeros_like(ctx)),target)) for r,ids,t,target,ctx in dev]
            by_penalty[reg]=np.nanmean(list(means_by_record(e).values()),axis=0)
        # Select the penalty separately for bend and load at each lead on development only.
        errors=np.stack(list(by_penalty.values()));indices=np.nanargmin(errors,axis=0);coef=np.zeros_like(bank[0])
        for h in range(3):
            for j in [0,1]:
                cols=slice(h*10+5*j,h*10+5*j+5);coef[:,cols]=bank[indices[h,j],:,cols]
        arrays[mode]=coef;selected[mode]=[[PENALTIES[v] for v in row] for row in indices];print(source,mode,selected[mode],flush=True)
    np.savez_compressed(out/'ridge.npz',**arrays);save(out/'FIT.json',{'source':source,'scale':sha(H/'model'/('scale-'+source+'.json')),'physical':velocity,'selected_penalties':selected,'coef':sha(out/'ridge.npz'),'train_files':len(fit),'development_files':len(develop),'model_plan':sha(H/'model/PLAN.json')})
if __name__=='__main__':fit(sys.argv[1])

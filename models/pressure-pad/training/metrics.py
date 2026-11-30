"""Aggregate by physical recording, hand and participant. Views are analyzed separately."""
from collections import defaultdict
import numpy as np
from scipy.stats import rankdata
def auc(truth,score):
    truth=np.asarray(truth,bool);p=int(truth.sum());n=len(truth)-p
    if not p or not n:return np.nan
    ranks=rankdata(score,method='average')
    return float((ranks[truth].sum()-p*(p+1)/2)/(p*n))
def finite_mean(x):
    a=np.asarray(x,'f8');good=np.isfinite(a);count=good.sum(axis=0)
    return np.divide(np.where(good,a,0).sum(axis=0),count,out=np.full(np.shape(count),np.nan,'f8'),where=count>0)
def record_groups(bank,indices):
    groups=np.unique(bank.rows[indices,0]);return [(int(g),np.flatnonzero(bank.rows[indices,0]==g))for g in groups]
def aggregate(bank,per_record):
    grouped=defaultdict(lambda:defaultdict(list))
    for i,val in per_record.items():
        r=bank.records[i];grouped[r['person']][r['side']].append(val)
    people={who:finite_mean([finite_mean(entries) for entries in sides.values()])for who,sides in grouped.items()}
    return finite_mean(list(people.values())),people
def auc_by_record(bank,indices,score,lead=1):
    targets=bank.batch_targets(bank.rows[indices,3:6])[:,lead].sum(-1);per={}
    for g,j in record_groups(bank,indices):
        valid=np.isfinite(targets[j])&np.isfinite(score[j])
        if valid.any():per[g]=auc(targets[j][valid]>=1,score[j][valid])
    return aggregate(bank,per)[0]
def jsonable(a):
    a=np.asarray(a)
    if a.ndim:return [jsonable(x) for x in a]
    return float(a) if np.isfinite(a) else None
def boot(people,seed=304118):
    keys=list(people);a=np.array([people[k] for k in keys],dtype='f8')
    if not a.size:return None
    rng=np.random.default_rng(seed);ix=rng.integers(0,len(a),(10000,len(a)))
    x=a[ix];cnt=np.isfinite(x).sum(1)
    val=np.divide(np.nansum(x,axis=1),cnt,out=np.full(cnt.shape,np.nan),where=cnt>0)
    out=np.full((2,)+a.shape[1:],np.nan)
    for index in np.ndindex(a.shape[1:]):
        v=val[(slice(None),)+index];v=v[np.isfinite(v)]
        if len(v) and np.isfinite(a[(slice(None),)+index]).sum()>=2:out[(slice(None),)+index]=np.quantile(v,[.025,.975])
    return jsonable(out)

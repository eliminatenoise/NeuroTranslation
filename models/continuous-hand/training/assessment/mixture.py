"""Causal selection of blends using errors from forecasts whose measurement has already arrived."""
from itertools import combinations_with_replacement
from pathlib import Path
import sys
import numpy as np
from scipy.signal import lfilter
H=Path(__file__).resolve().parents[1];sys.path.insert(0,str(H/'model'))
from records import PIP,OUTS,LEADS
GRID=np.asarray([[pick.count(i)/4 for i in range(4)] for pick in combinations_with_replacement(range(4),4)],dtype='f8')
# Keep physical and learned expert identity explicit for reproduction.
EXPERTS=('hold','physical','linear','attention')
HALFLIVES=(4.,16.,64.)
PRIORS=(2.,10.)

def target_joints(kind):
    return PIP if kind=='motion' else OUTS['force']
def available_speed(values,ids,kind):
    js=target_joints(kind);recent=values[ids[:,None]-np.arange(0,4)[None],:][:,:,js]
    differences=np.abs(np.diff(recent.astype('f8'),axis=1))
    n=np.isfinite(differences).sum((1,2))
    speed=np.divide(np.nansum(differences,axis=(1,2)),n,out=np.zeros(len(n)),where=n>0)
    thresholds=[.35,1.5] if kind=='motion' else [.5,3.]
    return np.searchsorted(thresholds,speed).astype('i1')
def blend_rows(experts,weights):
    """N x K x H x D times N x H x K, or H x K."""
    if np.asarray(weights).ndim==2:return np.einsum('nkhd,hk->nhd',experts,weights,optimize=True).astype('f4')
    return np.einsum('nkhd,nhk->nhd',experts,weights,optimize=True).astype('f4')
def loss_bank(experts,actual):
    # Predictions and outcomes refer to one horizon and matching observed joints.
    n=len(experts);out=np.empty((n,len(GRID)),dtype='f4')
    for start in range(0,n,384):
        stop=min(start+384,n);p=np.einsum('gk,nkd->ngd',GRID,experts[start:stop].astype('f8'),optimize=True)
        diff=np.abs(p-actual[start:stop,None,:]);ct=np.isfinite(diff).sum(2)
        out[start:stop]=np.divide(np.nansum(diff,axis=2),ct,out=np.full(ct.shape,np.nan),where=ct>0)
    return out
def validated_priors(experts,s,ids):
    # For development scoring only; no deployment caller invokes this routine.
    y=s.answers(ids);j=target_joints(s.kind);out=[]
    for h in range(3):
        out.append(np.nanmean(loss_bank(experts[:,:,h][:,:,j],y[:,h][:,j]),axis=0))
    return np.stack(out)
def arrival_tables(experts,values,ids,kind,stale=False,delay=0,activity=None):
    # All returns used at issuer index i finish strictly before the raw sample at ids[i].
    # The candidate input bank contains predictions only. No future-answer file is opened.
    group=available_speed(values,ids,kind) if activity is None else np.asarray(activity);j=target_joints(kind);tables=[]
    for h,lead in enumerate(LEADS):
        old=np.arange(len(ids));old=old[ids+lead<len(values)]
        arrival=np.searchsorted(ids,ids[old]+lead+delay,side='right');before=arrival<len(ids)
        old=old[before];arrival=arrival[before]
        source=old-4 if stale else old
        take=source>=0;old,source,arrival=old[take],source[take],arrival[take]
        end=ids[source]+lead
        if not np.all(end<ids[arrival]):raise AssertionError('Feedback arrived after the current issue')
        actual=(values[end]-values[ids[source]])[:,j]
        losses=loss_bank(experts[old,:,h,:][:,:,j],actual)
        keep=np.all(np.isfinite(losses),axis=1)
        tables.append((arrival[keep],group[old[keep]],losses[keep]))
    return group,tables

def accumulator(at,losses,n,beta,max_issue=None):
    if max_issue is not None:
        mask=at<=max_issue;at,losses=at[mask],losses[mask]
    if not len(at):return np.zeros((n,losses.shape[1]),dtype='f8'),np.zeros(n)
    counts=lfilter([1.],[1.,-beta],np.ones(len(at)));total=lfilter([1.],[1.,-beta],losses.astype('f8'),axis=0)
    lookup=np.searchsorted(at,np.arange(n),side='right')-1;available=lookup>=0;lookup=np.maximum(lookup,0)
    return total[lookup]*available[:,None],counts[lookup]*available
def choose_one(group,table,prior,params,physical_only=False,max_issue=None):
    n=len(group);at,past_group,losses=table
    allowed=np.flatnonzero((GRID[:,2:]==0).all(1)) if physical_only else np.arange(len(GRID))
    beta=2**(-1/params['half_life']);pseudo=params['prior_count']
    ls=losses[:,allowed];start=np.asarray(prior,dtype='f8')[allowed]
    ss,nn=accumulator(at,ls,n,beta,max_issue);fallback=(ss+pseudo*start)/(nn[:,None]+pseudo)
    if params['context']:
        estimate=fallback.copy()
        for g in (0,1,2):
            pool=past_group==g;loc=group==g
            sub,cnt=accumulator(at[pool],ls[pool],n,beta,max_issue)
            estimate[loc]=(sub[loc]+pseudo*fallback[loc])/(cnt[loc,None]+pseudo)
    else:estimate=fallback
    ordered=at if max_issue is None else at[at<=max_issue]
    return allowed[np.argmin(estimate,axis=1)],np.searchsorted(ordered,np.arange(n),side='right')

def apply(experts,group,tables,prior,params,physical_only=False,max_issue=None,return_weights=False):
    ixs=np.empty((len(group),3),'i2');counts=np.empty((len(group),3),'i4')
    for h,tab in enumerate(tables):
        ixs[:,h],counts[:,h]=choose_one(group,tab,prior[h],params,physical_only,max_issue)
    w=GRID[ixs];res=blend_rows(experts,w)
    return (res,w,counts) if return_weights else res

def fixed(experts,prior,physical_only=False):
    allowed=np.flatnonzero((GRID[:,2:]==0).all(1)) if physical_only else np.arange(len(GRID))
    ix=allowed[np.argmin(np.asarray(prior)[:,allowed],axis=1)]
    return blend_rows(experts,GRID[ix])

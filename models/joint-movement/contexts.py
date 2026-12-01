"""Construct the original five-system context from earlier trials in one recording."""
import numpy as np
import torch


def block(index):
    if index==0: return 0
    if index<4: return 1
    if index<12: return 2
    return 3+(index-12)//12


def padded(x,n):
    return np.pad(x,(0,n-len(x))).astype(np.float32)


def summary(v,width):
    a=v.reshape(-1,v.shape[-1]).astype(float)
    return np.r_[padded(a.mean(0),width),padded(a.std(0),width)]


def grasp_summary(values,d):
    if d>=3:
        return np.zeros(195,np.float32)
    a=values.reshape(-1,128).astype(float);v=a[:,:64];mask=a[:,64:]
    mass=np.maximum(mask.sum(0),1);center=(v*mask).sum(0)/mass
    spread=np.sqrt(((v-center)**2*mask).sum(0)/mass)
    return np.r_[center,spread,mask.mean(0),np.eye(3)[d]].astype(np.float32)


def context_blocks(d,data):
    n,b,pop,t,trial=(data[k] for k in ('n','b','pop','time','trial'))
    stops=np.r_[0,np.flatnonzero(np.diff(trial)!=0)+1,len(trial)]
    groups=[np.arange(i,j) for i,j in zip(stops[:-1],stops[1:])]
    blocks=np.asarray([block(i) for i in range(len(groups))])
    row_map=np.empty(len(trial),np.int64)
    previous={}
    bank=dict(legacy=[],n=[],b=[],pop=[],dt=[],kind=[],n_seen=[],b_seen=[],domain=[])
    for index in np.unique(blocks):
        which=np.flatnonzero(blocks==index)
        start,at=which[0],groups[which[0]][0]
        tokens=[]
        for j in range(max(0,start-8),start):
            ix=groups[j]
            if j not in previous:
                previous[j]=dict(legacy=grasp_summary(n[ix],d),n=summary(n[ix],128),b=summary(b[ix],44),
                                 pop=summary(pop[ix],12),kind=1,
                                 n_seen=bool(n[ix,:,64:].any()) if d<3 else True,
                                 b_seen=bool(b[ix,:,22:].any()) if d<3 else True)
            tokens.append({**previous[j],'dt':t[ix[-1]]-t[at]})
        for k in range(8):
            a,c,v=n[at,k],b[at,k],pop[at,k]
            tokens.append(dict(legacy=grasp_summary(a,d),n=np.r_[padded(a,128),np.zeros(128)],
                               b=np.r_[padded(c,44),np.zeros(44)],pop=np.r_[padded(v,12),np.zeros(12)],
                               dt=(k-7)*.04,kind=2,n_seen=bool(a[64:].any()) if d<3 else True,
                               b_seen=bool(c[22:].any()) if d<3 else True))
        for key in ('legacy','n','b','pop','dt','kind','n_seen','b_seen'):
            a=np.asarray([v[key] for v in tokens])
            dtype=bool if key.endswith('_seen') else (np.int64 if key=='kind' else np.float32)
            out=np.zeros((16,*a.shape[1:]),dtype=dtype)
            out[-len(a):]=a
            bank[key].append(out)
        bank['domain'].append(d)
        row_map[np.concatenate([groups[j] for j in which])]=int(index)
    return {k:torch.from_numpy(np.asarray(v)) for k,v in bank.items()}, torch.from_numpy(row_map)


def cheap_states(ctx,mode):
    ns=ctx['n_seen']&(mode!=1);bs=ctx['b_seen']&(mode!=0);present=ns|bs
    count=present.sum(1,keepdim=True).clamp_min(1)
    x=torch.cat((ctx['legacy']*ns[:,:,None],ctx['n']*ns[:,:,None],ctx['pop']*ns[:,:,None],ctx['b']*bs[:,:,None]),-1)
    return torch.cat((x.sum(1)/count,torch.nn.functional.one_hot(ctx['domain'],5).float(),
          torch.nn.functional.one_hot(torch.full_like(ctx['domain'],mode),3).float(),
          ((ctx['kind']==1)&present).sum(1,keepdim=True)/count),1)*present.any(1,keepdim=True)

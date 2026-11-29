"""Train candidate recurrent models, choosing depth and stopping on development recordings only."""
from pathlib import Path
from time import monotonic
import argparse,os,sys
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import save_file,load_file
from contact import *

def plan():
    p=FOLDER/'FIT-PLAN.json'
    if p.exists():return
    save(p,{'utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'protocol':sha(FOLDER/'PLAN.json'),
       'loss':'Smooth L1 on finite instrument-specific targets after fitting-only scaling. Weight mean hand touch 0.50, motion coordinates 0.25 and remaining touch outputs 0.25 (where available). Leads 100/300/600 ms weighted 0.18/0.64/0.18.',
       'selection':'Validation uses up to 18 uniformly spaced times per development episode, both hands, all six modes on the same schedule. Equalize time and repeated hands within recording, recording within task, task within source and the three sources. Rank 300 ms mean-touch MAE (50%), movement (25%) and remaining touch (25%), in fitting units. Flat selection weights across six input modes. Compare recurrence 1,2,4 and test 6,8, extending if a boundary materially improves. Prefer fewer passes within 0.001 of the minimum. Nine epochs without a 0.0005 improvement after initial training stop each candidate. Report the full development grids.',
       'inputs':'24 random examples per source per optimizer step from equal-weight source task and episode sampling, a random hand and input set. 36 updates/epoch. Training histories are never shared across recording boundaries. Frozen and fully trainable inherited blocks and a fresh network differ under otherwise matched training.',
       'baseline':'The held assessment separately compares literal last value if observed, fitting median if hidden, regularized linear prediction, and development-selected combination. Do not use the reserved measurements to choose the model.'})

def losses(pred,target):
    ok=torch.isfinite(target);diff=F.smooth_l1_loss(pred,torch.nan_to_num(target),reduction='none',beta=.2)
    horizons=torch.tensor([.18,.64,.18])[None,:,None]
    return sum(weight*(diff[:,:,sl]*ok[:,:,sl]*horizons).sum()/(ok[:,:,sl]*horizons).sum().clamp(min=1)
               for sl,weight in [(slice(5,6),.50),(slice(0,5),.25),(slice(6,12),.25)])
def mean(a,axis=0):
    count=np.isfinite(a).sum(axis)
    return np.divide(np.nansum(a,axis),count,out=np.full(np.shape(count),np.nan),where=count>0)

def dev_rows(dataset):
    k,t,side=dataset.schedule(18)
    out=[]
    for m in range(len(MODES)):
        feat=dataset.batch(k,t,side,np.full(len(k),m));out.append(tuple(torch.from_numpy(a) for a in feat))
    return k,out

def grouped(scores,keys,recs):
    by={}
    for k in np.unique(keys):
        meta=recs[k].meta;b=by.setdefault(meta['domain'],{});b.setdefault(meta['task'],[]).append(mean(scores[keys==k]))
    return {s:mean(np.stack([mean(np.stack(vals)) for vals in by[s].values()])) for s in by}

@torch.inference_mode()
def evaluate(net,passes,dev,k,features):
    net.eval();scores=[]
    for s,v,d,side,truth in features:
        pred=torch.cat([net(a,b,c,e,passes) for a,b,c,e in zip(s.split(384),v.split(384),d.split(384),side.split(384))])
        err=(pred[:,1]-truth[:,1]).abs().numpy()
        x=np.column_stack([err[:,5],mean(err[:,:5],1),mean(err[:,6:],1)])
        groups=grouped(x,k,dev.streams);scores.append({n:vv.tolist() for n,vv in groups.items()})
    metric=float(np.mean([np.asarray(row[s])@[.50,.25,.25] for row in scores for s in row]))
    if not np.isfinite(metric):raise ValueError('Development targets missing for model comparison.')
    return metric,scores

def fit(name):
    plan();torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS','2')));torch.set_num_interop_threads(1);torch.manual_seed(SEED)
    feat,style=VARIANTS[name];folder=FITS/name;folder.mkdir(parents=True,exist_ok=True)
    if (folder/'FIT.json').exists():raise ValueError('A completed fit already exists. Use its receipt.')
    train=Dataset([r for r in records(['fit'],feat) if len(r.v)>=15])
    dev=Dataset([r for r in records(['development'],feat) if len(r.v)>=15]);k,features=dev_rows(dev)
    net=ContactNet(train.vision.shape[1],style);opt=torch.optim.AdamW((p for p in net.parameters() if p.requires_grad),lr=.0008,weight_decay=.015)
    rng=np.random.default_rng(SEED);depth_rng=np.random.default_rng(SEED+1);best={d:(float('inf'),0) for d in (1,2,4)}
    history=[];start=monotonic();epoch=0
    while True:
        epoch+=1;net.train()
        for j in range(36):
            batch=train.sample(rng,24);a,b,c,hand,y=(torch.from_numpy(v) for v in batch)
            depth=int(depth_rng.choice([1,2,4],p=[.25,.5,.25]));pred=net(a,b,c,hand,depth)
            loss=losses(pred,y);opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.5);opt.step()
        # All depths are evaluated at every third epoch. The three-step interval preserves optimizer work across candidates.
        if epoch%3:continue
        scores={}
        for depth in best:
            value,_=evaluate(net,depth,dev,k,features);scores[depth]=value
            if value<best[depth][0]-.0005:
                best[depth]=(value,epoch);save_file({n:p.detach().contiguous() for n,p in net.state_dict().items()},str(folder/f'pass-{depth}.safetensors'))
        history.append({'epoch':epoch,'scores':scores});print(name,epoch,{k:round(v,5) for k,v in scores.items()},flush=True)
        if epoch>=15 and epoch-max(age for _,age in best.values())>=9:break
    grid=[]
    for depth,weight_depth in [(1,1),(2,2),(4,4),(6,4),(8,4)]:
        net.load_state_dict(load_file(str(folder/f'pass-{weight_depth}.safetensors')));value,details=evaluate(net,depth,dev,k,features)
        grid.append({'passes':depth,'weight_depth':weight_depth,'score':value,'source_modes':details})
    while grid[-1]['score']<min(x['score'] for x in grid[:-1])-.002:
        depth=grid[-1]['passes']+4;value,details=evaluate(net,depth,dev,k,features)
        grid.append({'passes':depth,'weight_depth':4,'score':value,'source_modes':details})
    lo=min(x['score'] for x in grid);chosen=min((x for x in grid if x['score']<=lo+.001),key=lambda x:(x['passes'],x['score']))
    filename='pass-'+str(chosen['weight_depth'])+'.safetensors'
    save(folder/'FIT.json',{'name':name,'file':filename,'sha256':sha(folder/filename),'passes':chosen['passes'],'score':chosen['score'],
        'epochs':epoch,'parameters':sum(p.numel() for p in net.parameters()),'trainable':sum(p.numel() for p in net.parameters() if p.requires_grad),
        'fit_episodes':len(train.streams),'development_episodes':len(dev.streams),'elapsed_s':monotonic()-start,'history':history,'grid':grid,
        'inputs':{n:sha(FOLDER/('INPUT-'+n+'.json')) for n in SOURCES},'source_scale':sha(FOLDER/'SCALES.json'),'plan':sha(FOLDER/'FIT-PLAN.json')})
if __name__=='__main__':fit(sys.argv[1])

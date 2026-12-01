"""Matched BRML and multi-source training, with independent person and object reservations."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from time import monotonic
import argparse,os,sys
import numpy as np
import torch
from safetensors.torch import load_file,save_file
from torch.nn import functional as fn
from data import H,CACHE,sha,read,save,SEED,SOURCES,MODE_NAMES,USE,LEADS,Record,source_records,centers,zscore,make_features,observation,baseline,targets
from network import LoadMotionNet,PREVIOUS,description
FITS=H/'model/fits'
VARIANTS={'brml':('base',True,False),'extra-brml':('extra',True,False),'pooled':('pool',True,False),'fresh':('pool',False,False),'autoregressive':('pool',True,True)}
def useful_records(source,role):
    partial=source=='brml' and not (H/'source/BRML-STREAMS.json').exists()
    records=source_records(source,role,False,partial=partial)
    if partial:
        enrolled=read(H/'source/BRML-FILES.json')
        want={r['key'] for r in enrolled if r['role']==role and r['object']!='soft ellipsoid'}
        if want!={r.key for r in records}:raise ValueError('Still preparing the full BRML '+role+' population')
    if not records:raise ValueError('Missing '+role+' data for '+source)
    return records
def get_scales(source,records):
    val=centers(records)[source];file=H/'model'/('scale-'+source+'.json')
    if file.exists():
        if val!=read(file):raise ValueError('Fitting scale no longer matches complete source '+source)
    else:save(file,val)
    return val
def stable(key):return int.from_bytes(sha256((str(SEED)+'/'+key).encode()).digest()[:8],'big')
class Corpus:
    def __init__(self,records,settings):
        self.rec=records;self.keys={};self.groups={};pools={};v=[];start=0
        ends=[];beg=[];ctx=[];domains=[]
        for i,r in enumerate(records):
            pools.setdefault(r.source,[]).append(i);v.append(zscore(r.v,settings,r.source));beg.append(start);start+=len(r.v);ends.append(start)
            ctx.append(description(r.source,r.obj));domains.append(r.domain)
        self.values=np.concatenate(v);self.start=np.asarray(beg);self.end=np.asarray(ends);self.ctx=np.asarray(ctx,'f4');self.dom=np.asarray(domains,dtype='i8')
        for name,ix in pools.items():
            # Choose a person, then their object/task, then a trial with equal probability at each level.
            from collections import Counter
            ntr=Counter((records[i].person,records[i].obj) for i in ix);nobj=Counter(p for p,_ in ntr)
            w=np.array([1/(ntr[records[i].person,records[i].obj]*nobj[records[i].person]) for i in ix])
            self.groups[name]=(np.asarray(ix),w/w.sum())
    def draw(self,rng,n,source):
        groups,p=self.groups[source];k=rng.choice(groups,size=n,p=p);total=(self.end[k]-self.start[k]-10)//5+1
        off=9+5*(rng.random(n)*total).astype(int);ids=self.start[k]+off
        modes=rng.choice(len(MODE_NAMES),n,p=([.18,.20,.24,.08,.12,.10,.08] if source=='reach' else [.22,.22,.30,.10,.08,.08,0]))
        c=self.ctx[k].copy();c[rng.random(n)<.65]=0
        return k,ids,modes,c
    def batch(self,k,ids,modes,ctx):
        z=self.values;past=z[ids[:,None]+np.arange(-8,1)]
        x=make_features(past,modes);end=ids[:,None]+LEADS
        y=np.where((end<self.end[k,None])[:,:,None],z[np.minimum(end,self.end[k,None]-1),:10],np.nan).astype('f4')
        return tuple(torch.as_tensor(a) for a in (x,self.dom[k],ctx,baseline(x),y,modes))

def validation(records,settings,cap=280):
    items=[]
    for source in sorted({r.source for r in records}):
        files=[r for r in records if r.source==source]
        points=sorted([(stable(r.key+'/'+str(t)),r.key,t,i) for i,r in enumerate(files) for t in r.times()],key=lambda a:a[0])[:cap]
        by={}
        for _,key,t,i in points:by.setdefault(i,[]).append(t)
        groups={};counts=[]
        for i,ids in by.items():
            r=files[i];z=zscore(r.v,settings,r.source);ids=np.array(sorted(ids));y=targets(z,ids)
            for mode in ('bend','load','paired'):
                m=MODE_NAMES.index(mode);x=observation(z,ids,m);a=baseline(x);ctx=np.zeros((len(x),10),'f4');d=np.full(len(x),r.domain,'i8')
                # Reduce across the observed target modalities with equal weight. Report by source and mode after fitting.
                groups.setdefault(mode,[]).append((x,d,ctx,a,y))
        for mode,rows in groups.items():items.append((source,mode,tuple(torch.as_tensor(np.concatenate(a)) for a in zip(*rows))))
    return items
@torch.no_grad()
def evaluate(net,dev,k):
    out={}
    for source,mode,(x,d,c,a,y) in dev:
        pred=torch.cat([net(xx,dd,cc,k,aa) for xx,dd,cc,aa in zip(x.split(384),d.split(384),c.split(384),a.split(384))])
        e=(pred[:,1]-y[:,1]).abs();out[source+'_'+mode]=(float(torch.nanmean(e[:,:5])),float(torch.nanmean(e[:,5:])))
    all_=float(np.mean(list(out.values())));br=float(np.mean([v for n,v in out.items() if n.startswith('brml')]))
    return .6*br+.4*all_,br,out
def loss(pred,y,mode):
    valid=torch.isfinite(y);aa=fn.smooth_l1_loss(pred,torch.nan_to_num(y),reduction='none',beta=.2)
    leads=torch.as_tensor([.18,.64,.18])[:,None]
    total=0.
    for i in [0,1]:
        which=slice(i*5,(i+1)*5);weights=valid[:,:,which]*leads
        # Train absolute cross-modal inference and observed-target changes in the same shared model.
        present=torch.as_tensor(USE[:,i].copy())[mode]
        weights=weights*torch.where(present,1.,.55)[:,None,None]
        total=total+(aa[:,:,which]*weights).sum()/weights.sum().clamp_min(1)
    return total*.5
def fit(name):
    target=FITS/name;target.mkdir(parents=True,exist_ok=True)
    if (target/'FIT.json').is_file():raise ValueError('This fit has a completed receipt.')
    schedule,inherit,ar=VARIANTS[name];sources=SOURCES if schedule=='pool' else ('brml',)
    files={s:useful_records(s,'fit') for s in sources};settings={s:get_scales(s,files[s]) for s in sources}
    train=[r for s in sources for r in files[s]];dataset=Corpus(train,settings);del files,train
    dev=validation([r for s in sources for r in useful_records(s,'development')],settings)
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS',3)));torch.set_num_interop_threads(1);torch.manual_seed(SEED)
    path=PREVIOUS/'weights/attention.safetensors';net=LoadMotionNet(path if inherit else None,ar)
    opt=torch.optim.AdamW(net.parameters(),lr=.00075,weight_decay=.012)
    rng=np.random.default_rng(SEED);more=np.random.default_rng(SEED+17);kd=np.random.default_rng(SEED+19)
    begin=monotonic();hist=[];best={k:(float('inf'),0) for k in (1,2,4)};epoch=0
    while True:
        epoch+=1;net.train()
        for _ in range(36):
            values=[dataset.draw(rng,112,'brml')]
            if schedule=='extra':values.append(dataset.draw(more,72,'brml'))
            if schedule=='pool':
                for src in ['handdata','reach']:values.append(dataset.draw(more,36,src))
            k,ids,m,c=[np.concatenate(a) for a in zip(*values)]
            x,d,c,a,y,m=dataset.batch(k,ids,m,c);opt.zero_grad(set_to_none=True)
            error=loss(net(x,d,c,int(kd.choice([1,2,4])),a),y,m);error.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True);opt.step()
        net.eval();r={}
        for passes in (1,2,4):
            score,br,table=evaluate(net,dev,passes);criterion=br if schedule!='pool' else score
            r[str(passes)]={'score':criterion,'brml':br,'sources':table}
            if criterion<best[passes][0]-.0008:
                best[passes]=criterion,epoch;f=target/f'pass-{passes}.safetensors';tmp=f.with_suffix('.partial');save_file(net.state_dict(),str(tmp));os.replace(tmp,f)
        hist.append(r);print(name,epoch,[round(r[str(k)]['score'],4) for k in (1,2,4)],flush=True)
        if epoch-max(v[1] for v in best.values())>=9:break
    variants=[]
    for k,passes in [(1,1),(2,2),(4,4),(4,6),(4,8)]:
        net.load_state_dict(load_file(str(target/f'pass-{k}.safetensors')));s,b,table=evaluate(net,dev,passes);variants.append({'weight_depth':k,'passes':passes,'score':b if schedule!='pool' else s,'brml':b,'sources':table})
    while variants[-1]['score']<min(v['score'] for v in variants[:-1])-.004:
        k=variants[-1]['passes']+4;s,b,table=evaluate(net,dev,k);variants.append({'weight_depth':4,'passes':k,'score':b if schedule!='pool' else s,'brml':b,'sources':table})
    lo=min(v['score'] for v in variants);sel=min((v for v in variants if v['score']<=lo+.0007),key=lambda v:(v['passes'],v['score']))
    save(target/'FIT.json',{'name':name,'initial':sha(path) if inherit else 'fresh','autoregressive':ar,'sources':sources,'person_roles':{s:sorted({r.person for r in dataset.rec if r.source==s}) for s in sources},'scale':{s:sha(H/'model'/('scale-'+s+'.json')) for s in sources},'seconds':monotonic()-begin,'parameters':sum(p.numel() for p in net.parameters()),'batch_scheme':schedule,'epochs':epoch,'best':best,'selected':sel,'depth_grid':variants,'weights':{k:sha(target/f'pass-{k}.safetensors') for k in (1,2,4)},'history':hist})
def restore(name):
    folder=FITS/name;info=read(folder/'FIT.json');sel=info['selected'];k=sel['weight_depth'];f=folder/f'pass-{k}.safetensors'
    if sha(f)!=info['weights'][str(k)]:raise ValueError('Changed fit')
    net=LoadMotionNet(autoregressive=info['autoregressive']);net.load_state_dict(load_file(str(f)));return net.eval(),sel['passes']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('variant',choices=VARIANTS);fit(p.parse_args().variant)

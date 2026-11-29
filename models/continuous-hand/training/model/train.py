"""Balanced fitting and independent selection of recurrent depth on development recordings."""
import argparse,hashlib,os
from pathlib import Path
from time import monotonic
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import load_file,save_file
from records import H,LEADS,PIP,MODES,OUTS,SEED,flags,load_streams,features,physical,read,save,sha,file_loss,group_stat
from network import HistoryNet,PRIOR
HERE=H/'model';DEPTHS=(1,2,4);INITIAL=PRIOR/'starting-attention.safetensors'
DAMP=np.asarray([.6,.4,.2],dtype='f4')
VARIANTS={
 'db1':((1,),'motion','fresh',False),'old':((1,5),'motion','fresh',False),
 'pooled':((1,5,2),'motion','fresh',False),'more-motion':((1,5,2),'more-motion','fresh',False),
 'joint':((1,5,2),'joint','fresh',False),'inherited':((1,5,2),'joint','inherited',False),
 'autoregressive':((1,5,2),'joint','inherited',True),'force':((2,),'force','fresh',False)}

class Corpus:
    def __init__(self,streams):
        self.records=[];starts=[];ends=[];v=[];e=[];a=[];d=[];available=[]
        n=0
        for s in streams:
            starts.append(n);n+=len(s.data);ends.append(n)
            self.records.append((s.db,s.person,s.ex,s.kind));v.append(s.data);e.append(s.electric);a.append(s.accel)
            d.append(int(s.kind=='force'));available.append((s.has_emg,s.has_acc))
        self.start=np.asarray(starts);self.end=np.asarray(ends);self.available=np.asarray(available)
        self.task=np.asarray(d);self.v=np.concatenate(v);self.e=np.concatenate(e);self.a=np.concatenate(a)
        self.pools={}
        for kind in ('motion','force'):
            ids=[i for i,r in enumerate(self.records) if r[3]==kind]
            if not ids:continue
            w=np.array([1/sum(1 for j in ids if self.records[j][0]==self.records[i][0]) for i in ids])
            self.pools[kind]=(np.asarray(ids),w/w.sum())
    def draw(self,rng,n,kind):
        selected,probs=self.pools[kind];groups=rng.choice(selected,size=n,p=probs)
        counts=(self.end[groups]-self.start[groups]-10)//5+1
        at=self.start[groups]+9+5*(rng.random(n)*counts).astype(int)
        modes=rng.choice(len(MODES),size=n,p=[.24,.18,.12,.23,.09,.09,.05] if kind=='motion' else [.25,0,.15,.30,.13,.12,.05])
        return groups,at,modes
    def batch(self,groups,indices,modes):
        x=features(self.v,self.e,self.a,indices,'all')
        md=np.stack([flags(m) for m in MODES])[modes];md[:,1:]*=self.available[groups]
        x[:,:,:54]*=md[:,None,0:1];x[:,:,54:77]*=md[:,None,1:2];x[:,:,77:82]*=md[:,None,2:3]
        x[:,:,82:]=md[:,None,:]
        subset=modes==MODES.index('middle')
        if subset.any():
            omitted=sorted(set(range(18))-set(PIP))
            for offset in (0,18,36):
                x[np.ix_(subset,np.arange(8),np.array(omitted)+offset)]=0.
        last=self.v[indices];speed=np.nan_to_num(last-self.v[indices-2])*.5
        base=(speed[:,None,:]*LEADS[None,:,None]*DAMP[None,:,None]).astype('f4')
        base*=md[:,0,None,None];base[np.ix_(subset,np.arange(3),np.array(sorted(set(range(18))-set(PIP))))]=0
        endpoints=indices[:,None]+LEADS;valid=endpoints<self.end[groups,None]
        future=self.v[np.minimum(endpoints,self.end[groups,None]-1)]-last[:,None,:]
        y=np.where(valid[:,:,None],future,np.nan).astype('f4')
        return tuple(torch.from_numpy(v) for v in (x,self.task[groups].astype('i8'),base,y))

def anchor(s,ids,mode):
    result=(physical(s,ids)*DAMP[None,:,None]).astype('f4')
    if not flags(mode)[0]:return np.zeros_like(result)
    if mode=='middle':result[:,:,np.array(sorted(set(range(18))-set(PIP)))]=0
    return result

def planned_rows(s,amount=64):
    ids=s.issues()
    if len(ids)<=amount:return ids
    # One fixed time from each equally sized part of the file. All choices are independent of the movement.
    rng=np.random.default_rng(SEED+s.db*10000+s.person*113+s.ex)
    return np.asarray([part[rng.integers(len(part))] for part in np.array_split(ids,amount)],dtype='i4')

def evaluation_set(streams):
    items=[]
    for s in streams:
        ids=planned_rows(s,96 if s.kind=='force' else 80);y=s.answers(ids)
        modes=('body','all','muscle') if s.kind=='force' else ('body','middle','all')
        for mode in modes:
            x=torch.from_numpy(s.features(ids,mode));t=torch.full((len(ids),),int(s.kind=='force'),dtype=torch.long)
            base=torch.from_numpy(anchor(s,ids,mode));items.append((s,mode,x,t,base,y))
    return items

def evaluation(model,items,depth):
    vals={}
    with torch.inference_mode():
        for s,mode,x,t,base,y in items:
            pred=model(x,t,depth,base).numpy()
            val=file_loss(y,pred,s.kind)
            vals.setdefault((s.kind,mode),[]).append((s.db,s.person,s.ex,val))
    by={k:group_stat(v) for k,v in vals.items()}
    kind_scores={}
    for kind in ('motion','force'):
        scores=[]
        for (k,m),cohorts in by.items():
            if k!=kind:continue
            scores.append(np.mean([r['value'] for r in cohorts.values()]))
        if scores:kind_scores[kind]=float(np.mean(scores))
    # Both outputs are reported in the natural units; the objective normalizes by fixed training scales.
    score=(kind_scores.get('motion',0)/5 if 'motion' in kind_scores else 0)+(kind_scores.get('force',0)/8 if 'force' in kind_scores else 0)
    score/=len(kind_scores)
    return score,{kind+'/'+mode:{db:row['value'] for db,row in cohorts.items()} for (kind,mode),cohorts in by.items()}

def loss_for(pred,y,task):
    good=torch.isfinite(y);vals=F.smooth_l1_loss(pred/12,torch.nan_to_num(y)/12,beta=.30,reduction='none')
    motion=torch.zeros(18);motion[:12]=.25/12;motion[PIP]+=.75/4
    force=torch.zeros(18);force[12:]=1/6
    w=torch.where((task==0)[:,None],motion[None],force[None])[:,None]*torch.tensor([.18,.64,.18])[None,:,None]*good
    return (vals*w).sum()/w.sum().clamp_min(1.)

def fit(variant):
    dbs,kind,init,ar=VARIANTS[variant];folder=HERE/'fits'/variant;folder.mkdir(exist_ok=True,parents=True)
    if (folder/'FIT.json').is_file():raise ValueError('Completed model fit already has a receipt.')
    rules=read(HERE/'TRAINING-RULES.json')['development_grid'];source_kinds=('motion','force') if kind=='joint' else ('force',) if kind=='force' else ('motion',)
    all_streams=load_streams('fit',dbs,source_kinds);corpus=Corpus(all_streams);del all_streams
    dev=evaluation_set(load_streams('development',dbs,source_kinds))
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS',3)));torch.set_num_interop_threads(1)
    torch.manual_seed(SEED);model=HistoryNet(INITIAL if init=='inherited' else None,autoregressive=ar)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.00085,weight_decay=.012)
    motion_rng=np.random.default_rng(SEED);extra_rng=np.random.default_rng(SEED+19);depth_rng=np.random.default_rng(SEED+29)
    best={k:(float('inf'),0) for k in DEPTHS};hist=[];epoch=0;begin=monotonic()
    while True:
        epoch+=1;model.train()
        for _ in range(rules['batches_per_epoch']):
            which='force' if kind=='force' else 'motion'
            g,ids,m=corpus.draw(motion_rng,rules['batch'],which)
            if kind in ('joint','more-motion'):
                gg,ii,mm=corpus.draw(extra_rng,rules['batch']//3,'force' if kind=='joint' else 'motion')
                g=np.r_[g,gg];ids=np.r_[ids,ii];m=np.r_[m,mm]
            x,task,bas,y=corpus.batch(g,ids,m)
            k=int(depth_rng.choice(DEPTHS));p=model(x,task,k,bas);loss=loss_for(p,y,task)
            optimizer.zero_grad(set_to_none=True);loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1,error_if_nonfinite=True);optimizer.step()
        model.eval();row={}
        for depth in DEPTHS:
            v,s=evaluation(model,dev,depth);row[str(depth)]={'score':v,'component':s}
            if v<best[depth][0]-.001:
                best[depth]=v,epoch;file=folder/f'pass-{depth}.safetensors';tmp=file.with_suffix('.partial')
                save_file(model.state_dict(),str(tmp));tmp.replace(file)
        hist.append(row);print(variant,epoch,[(k,round(row[str(k)]['score'],5)) for k in DEPTHS],flush=True)
        if epoch-max(i for _,i in best.values())>=rules['max_stale_epochs']:break
    winning=min(DEPTHS,key=lambda k:(best[k][0],k))
    save(folder/'FIT.json',{'variant':variant,'dbs':dbs,'tasks':source_kinds,'initialization':init,'autoregressive_output':ar,
         'seed':SEED,'parameters':sum(p.numel() for p in model.parameters()),'epochs':epoch,'best':best,'depth':winning,'seconds':monotonic()-begin,
         'weights':{str(k):sha(folder/f'pass-{k}.safetensors') for k in DEPTHS},
         'curve':hist,'objective':'Source-balanced development error averaged over visible-body, middle-only and complete sensor inputs on motion; force uses force history, complete sensors and EMG-only. Datasets and modes equally weighted. Scale 5 degrees (motion) and 8 calibration percentage points (force). No held outcomes took part.'})

def restore(variant,depth=None):
    p=HERE/'fits'/variant;r=read(p/'FIT.json');depth=depth or r['depth'];f=p/f'pass-{depth}.safetensors'
    if sha(f)!=r['weights'][str(depth)]:raise ValueError('Checkpoint has changed')
    model=HistoryNet(autoregressive=r['autoregressive_output']);model.load_state_dict(load_file(str(f)));return model.eval(),depth

if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('variant',choices=VARIANTS);fit(args.parse_args().variant)

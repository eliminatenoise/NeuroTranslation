"""Learn a timed scalp representation from the public NeuroTranslate 0.1 attention blocks."""
import argparse
from pathlib import Path
import time

import numpy as np
import torch
from torch import nn
from safetensors.torch import load_file,save_file
from common import HERE,H,SEED,read,save,sha,load_role,eligible,metrics,balanced_weights
import sys
PACKAGE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(PACKAGE))
from cue_network import TemporalBlock

SPECS={'pooled':('common',None,None),'full':('full',None,None),'fists':('common',0,None),
       'bilateral':('common',1,None),'execution':('common',None,0)}
class CueNet(nn.Module):
    def __init__(self,channels,inherit=None):
        super().__init__()
        self.input=nn.Linear(channels*10,48)
        self.position=nn.Parameter(torch.zeros(10,48));self.task=nn.Embedding(4,48)
        self.blocks=nn.ModuleList([TemporalBlock(48),TemporalBlock(48)])
        self.norm=nn.LayerNorm(48);self.output=nn.Linear(48,4);self.dropout=nn.Dropout(.18)
        if inherit:
            init=load_file(str(inherit))
            with torch.no_grad():
                self.position[:8].copy_(init['position']);self.position[8:].copy_(init['position'][-2:])
            for i,b in enumerate(self.blocks):
                pre=f'blocks.{i}.';b.load_state_dict({k[len(pre):]:v for k,v in init.items() if k.startswith(pre)})
            self.norm.load_state_dict({k[5:]:v for k,v in init.items() if k.startswith('norm.')})
    def forward(self,x,kind):
        z=self.input(x)+self.position[:x.shape[1]]+self.task(kind)[:,None]
        for _ in range(2):
            for block in self.blocks:z=block(z)
        pooled=self.norm(z[:,4:].mean(1))
        return self.output(self.dropout(pooled)).gather(1,kind[:,None]).squeeze(1)

def features(a):
    # The four 500 ms pre-cue bins are always earlier than a task forecast.
    base=a[:,:4].mean(1,keepdims=True)
    return np.concatenate((a,a-base),axis=2).reshape(len(a),a.shape[1],-1)

def normalized(a,mean,sd):
    raw=features(a)
    return torch.from_numpy(np.nan_to_num(np.clip((raw-mean)/sd,-6,6),nan=0).astype('f4'))

def predict(model,vec,kind,ix,h):
    output=[]
    model.eval()
    with torch.inference_mode():
        for offset in range(0,len(ix),512):
            rows=ix[offset:offset+512]
            output.append(torch.sigmoid(model(vec[rows,:4+2*h],kind[rows])).cpu().numpy())
    return np.concatenate(output)

def train(name,threads):
    torch.manual_seed(SEED);rng=np.random.default_rng(SEED)
    torch.set_num_threads(threads);torch.set_num_interop_threads(1)
    which,family,imagery=SPECS[name];fit=load_role('fit',[which]);dev=load_role('development',[which])
    mask=(np.ones(len(fit['y']),bool) if family is None else fit['family']==family)
    chosen=(np.ones(len(dev['y']),bool) if family is None else dev['family']==family)
    if imagery is not None:mask&=fit['imagery']==imagery;chosen&=dev['imagery']==imagery
    samples=features(fit[which][mask&eligible(fit,2)])[:,:8]
    mean=samples.mean((0,1),dtype=np.float64).astype('f4');sd=np.maximum(samples.std((0,1),dtype=np.float64),.06).astype('f4');del samples
    x,z=normalized(fit[which],mean,sd),normalized(dev[which],mean,sd)
    labels=torch.from_numpy(fit['y'].astype('f4'));groups=torch.from_numpy(fit['kind'].astype('i8'));dg=torch.from_numpy(dev['kind'].astype('i8'))
    model=CueNet(fit[which].shape[2],Path(__file__).resolve().with_name('initial.safetensors'))
    trainable=sum(p.numel() for p in model.parameters())
    optimizer=torch.optim.AdamW(model.parameters(),lr=.0008,weight_decay=.025)
    out=HERE/'attention';out.mkdir(exist_ok=True,parents=True)
    normalize=out/(name+'-scale.npz');np.savez_compressed(normalize,mean=mean,sd=sd)
    dmask=chosen&eligible(dev,2);didx=np.flatnonzero(dmask)
    indices={};weights={}
    for h in (1,2,3):
        idx=np.flatnonzero(mask&eligible(fit,h));indices[h]=idx;p=np.zeros(len(idx))
        for k in np.unique(fit['kind'][idx]):
            keep=fit['kind'][idx]==k
            p[keep]=balanced_weights(fit['person'][idx][keep],fit['y'][idx][keep])/len(np.unique(fit['kind'][idx]))
        weights[h]=p/p.sum()
    best=float('inf');epoch=0;best_epoch=0;trace=[];start=time.monotonic()
    while True:
        epoch+=1;model.train();losses=[]
        for step in range(max(12,int(np.ceil(len(indices[2])/192)))):
            h=(2,1,2,3)[step%4];idx=rng.choice(indices[h],size=192,replace=True,p=weights[h])
            yhat=model(x[idx,:4+2*h],groups[idx]);loss=nn.functional.binary_cross_entropy_with_logits(yhat,labels[idx])
            optimizer.zero_grad(set_to_none=True);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.);optimizer.step();losses.append(float(loss.detach()))
        p=predict(model,z,dg,didx,2)
        vals=[]
        for k in np.unique(dev['kind'][didx]):
            selection=dev['kind'][didx]==k
            vals.append(metrics(dev['y'][didx][selection],dev['person'][didx][selection],p[selection])['mean']['log_loss'])
        obj=float(np.mean(vals));trace.append({'epoch':epoch,'training_loss':float(np.mean(losses)),'development_conditional_log_loss':obj})
        if obj<best-.0001:
            best=obj;best_epoch=epoch;save_file(model.state_dict(),str(out/(name+'.safetensors')))
        if epoch-best_epoch>=8:break
        if epoch%24==0:optimizer.param_groups[0]['lr']*=.4
    model.load_state_dict(load_file(str(out/(name+'.safetensors'))))
    proba=np.full((len(dev['y']),3),np.nan)
    for h in (1,2,3):
        idx=np.flatnonzero(chosen&eligible(dev,h));proba[idx,h-1]=predict(model,z,dg,idx,h)
    np.savez_compressed(out/(name+'-dev.npz'),p=proba)
    save(out/(name+'.json'),{'source':which,'family':family,'imagery':imagery,'precision':'FP32','threads':threads,'params':trainable,
         'epochs':trace,'selected_epoch':best_epoch,'best':best,'source_init':sha(Path(__file__).resolve().with_name('initial.safetensors')),'weights':sha(out/(name+'.safetensors')),
         'scale':sha(normalize),'seconds':time.monotonic()-start})
    print(name,best_epoch,epoch,round(best,4),round(time.monotonic()-start,1),flush=True)

def probabilities_for(d,name,execution_to_imagery=False):
    which,family,imagery=SPECS[name];out=HERE/'attention';model=CueNet(d[which].shape[2])
    model.load_state_dict(load_file(str(out/(name+'.safetensors'))));s=np.load(out/(name+'-scale.npz'))
    x=normalized(d[which],s['mean'],s['sd'])
    kinds=(2*d['family'] if execution_to_imagery else d['kind'])
    g=torch.from_numpy(kinds.astype('i8'));allowed=np.ones(len(g),bool) if family is None else d['family']==family
    if imagery is not None and not execution_to_imagery:allowed&=d['imagery']==imagery
    p=np.full((len(g),3),np.nan)
    for h in (1,2,3):
        ids=np.flatnonzero(allowed&eligible(d,h))
        if len(ids):p[ids,h-1]=predict(model,x,g,ids,h)
    return p

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('name',choices=SPECS);parser.add_argument('--threads',type=int,default=4)
    args=parser.parse_args();train(args.name,args.threads)

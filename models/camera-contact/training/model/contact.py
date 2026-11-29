from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,os,sys
import numpy as np
import torch
from torch import nn
from safetensors.torch import load_file
from temporal import TemporalBlock
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'starting'
H=Path(os.environ.get('NEUROTRANSLATE_CONTACT_DATA',str(ROOT/'training-run'))).expanduser().resolve()
CACHE=H;FOLDER=H/'model';FITS=FOLDER/'fits';SEED=301714
def read(path):return json.loads(Path(path).read_text())
def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):
    p=Path(p);p.parent.mkdir(exist_ok=True,parents=True);tmp=p.with_suffix('.'+str(os.getpid())+'.part')
    tmp.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n');tmp.replace(p)
def scales():return read(ROOT/'scales.json')
SOURCES=['og','gala','syn'];MODES=['rgb','movement','touch','paired','rgb-movement','fused']
# vision, movement and touch. The auxiliary channels are movement sensors.
USE=np.asarray([[1,0,0],[0,1,0],[0,0,1],[0,1,1],[1,1,0],[1,1,1]],bool)
CHANNELS=27;OUTPUT=12;LEADS=np.array([1,3,6],int)
VARIANTS={'grid-inherit':('grid','inherit'),'grid-fresh':('grid','fresh'),'grid-frozen':('grid','frozen'),
          'dino-low':('70x126','inherit'),'dino-high':('126x224','inherit')}

@dataclass
class Record:
    meta: dict
    v: np.ndarray
    rgb: np.ndarray
    def times(self):return np.arange(8,len(self.v),5,dtype='i4')

def observation(v,visual,modes):
    flags=USE[modes]
    active=np.concatenate([np.repeat(flags[:,1:2],5,axis=1),np.repeat(flags[:,2:3],7,axis=1),
                           np.repeat(flags[:,1:2],15,axis=1)],axis=1)[:,None]
    raw=np.where(active,v,np.nan);level=raw[:,1:];last=raw[:,-1:];step=level-raw[:,:-1]
    clean=lambda a:np.clip(np.nan_to_num(a,nan=0.,posinf=0.,neginf=0.),-8,8).astype('f4')
    sensor=np.concatenate([clean(level),clean(level-last),clean(step),np.isfinite(level).astype('f4')],axis=2)
    cols=flags[:,0,None,None];img=np.where(cols,visual[:,1:],0.);delta=np.where(cols,visual[:,1:]-visual[:,:-1],0.)
    return sensor,np.concatenate([img,np.clip(delta,-8,8)],axis=2).astype('f4')

class Dataset:
    def __init__(self,streams):
        self.streams=streams;settings=scales()['sensors'];values=[];vision=[];self.begin=[];self.end=[];self.groups={};ix=0
        for r in streams:
            self.begin.append(ix);ix+=len(r.v);self.end.append(ix);s=r.meta['domain'];cfg=settings[s]
            values.append((r.v-np.asarray(cfg['center'],'f4'))/np.asarray(cfg['scale'],'f4'));vision.append(r.rgb)
            self.groups.setdefault(s,defaultdict(list))[r.meta['task']].append(len(values)-1)
        self.z=np.concatenate(values);self.vision=np.concatenate(vision)
        self.dom=np.asarray([SOURCES.index(r.meta['domain']) for r in streams],dtype='i8');self.begin=np.asarray(self.begin);self.end=np.asarray(self.end)
        self.pool={}
        for s,tasks in self.groups.items():
            keys=[k for group in tasks.values() for k in group];p=np.asarray([1/len(tasks[self.streams[k].meta['task']]) for k in keys])
            self.pool[s]=(np.array(keys),p/p.sum())
    def schedule(self,cap=None):
        k=[];idx=[];side=[]
        for i,r in enumerate(self.streams):
            t=r.times()
            if cap and len(t)>cap:t=t[np.linspace(0,len(t)-1,cap,dtype=int)]
            k.extend([i]*(2*len(t)));idx.extend(np.repeat(t,2));side.extend(np.tile([0,1],len(t)))
        return np.asarray(k),np.asarray(idx),np.asarray(side)
    def batch(self,k,t,side,modes,*,visual_delay=0,opposite=False,labels=True):
        at=self.begin[k]+t;offset=np.arange(-8,1);indices=at[:,None]+offset;domain=self.dom[k]
        pix=indices-visual_delay
        vi=self.vision[np.maximum(self.begin[k,None],pix)]
        if visual_delay:vi=np.where((pix>=self.begin[k,None])[:,:,None],vi,0)
        sensor,v=observation(self.z[indices,side[:,None]],vi,modes)
        truth=None
        if labels:
            goal=at[:,None]+LEADS;truth=self.z[np.minimum(goal,self.end[k,None]-1),side[:,None],:OUTPUT]
            truth=np.where((goal<self.end[k,None])[:,:,None],truth,np.nan)
        return sensor,v,domain,(1-side if opposite else side),truth
    def sample(self,rng,n):
        ks=[]
        for s in SOURCES:
            a,p=self.pool[s];ks.extend(rng.choice(a,size=n,p=p))
        k=np.asarray(ks);total=(self.end[k]-self.begin[k]-9)//5+1
        t=8+(rng.random(len(k))*total).astype(int)*5;side=rng.integers(2,size=len(k));m=rng.integers(len(MODES),size=len(k))
        return self.batch(k,t,side,m)

class ContactNet(nn.Module):
    def __init__(self,visual_width,style):
        super().__init__();w=48
        self.sensor=nn.Linear(CHANNELS*4,w);self.image=nn.Sequential(nn.Linear(visual_width*2,64),nn.GELU(),nn.Linear(64,w,bias=False))
        self.position=nn.Parameter(torch.zeros(8,w));self.domain=nn.Embedding(3,w);self.side=nn.Embedding(2,w)
        self.blocks=nn.ModuleList([TemporalBlock(w),TemporalBlock(w)]);self.norm=nn.LayerNorm(w)
        self.lead=nn.Embedding(3,w);self.previous=nn.Linear(OUTPUT,w,bias=False)
        self.readout=nn.Parameter(torch.zeros(3,w,OUTPUT));self.bias=nn.Parameter(torch.zeros(3,OUTPUT))
        if style!='fresh':
            weights=load_file(str(BASE/'weights/grasp.safetensors'))
            with torch.no_grad():self.position.copy_(weights['position'])
            for i,b in enumerate(self.blocks):
                prefix=f'blocks.{i}.';b.load_state_dict({k[len(prefix):]:v for k,v in weights.items() if k.startswith(prefix)})
            self.norm.load_state_dict({k[5:]:v for k,v in weights.items() if k.startswith('norm.')})
        if style=='frozen':
            self.blocks.requires_grad_(False);self.norm.requires_grad_(False);self.position.requires_grad_(False)
    def forward(self,sensor,visual,domain,side,passes):
        z=self.sensor(sensor)+self.image(visual)+self.position+self.domain(domain)[:,None]+self.side(side)[:,None]
        for _ in range(passes):
            for layer in self.blocks:z=layer(z)
        h=self.norm(z[:,-1]+.25*z.mean(1));anchor=sensor[:,-1,:OUTPUT]
        prev=torch.zeros_like(anchor);out=[]
        for j in range(3):
            q=self.norm(h+self.lead.weight[j]+self.previous(prev))
            prev=anchor+torch.bmm(q[:,None],self.readout[domain])[:,0]+self.bias[domain];out.append(prev)
        return torch.stack(out,1)
def records(roles,feature='grid'):
    result=[]
    for row in read(H/'records.json'):
        if row['role'] not in roles:continue
        p=H/'records'/(row['key']+'.npz')
        if sha(p)!=row['prepared_sha256']:raise ValueError('Training record differs: '+row['key'])
        with np.load(p,allow_pickle=False) as z:
            grid=z['grid'];v=z['signals']
            if feature!='grid':grid=np.column_stack([grid,z[{'70x126':'low','126x224':'high'}[feature]]])
        result.append(Record(row,v,grid))
    return result

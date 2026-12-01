"""Frozen checkpoints, independent physical experts and a matched roster for each model comparison."""
from pathlib import Path
import sys
import numpy as np
import torch
H=Path(__file__).resolve().parents[1];sys.path.insert(0,str(H/'model'))
from records import read,save,sha,LEADS,PIP,OUTS,group_stat,file_loss
from train import restore,anchor,planned_rows
from linear import supported, predict as ridge_predict, physical_forecast
from mixture import EXPERTS
PRIMARY={'motion':('body','middle','all'),'force':('body','all','muscle')}

@torch.inference_mode()
def network_output(stream,ids,mode,model,passes):
    result=[]
    for start in range(0,len(ids),512):
        block=ids[start:start+512]
        x=torch.from_numpy(stream.features(block,mode))
        typ=torch.full((len(x),),int(stream.kind=='force'),dtype=torch.long)
        base=torch.from_numpy(anchor(stream,block,mode))
        result.append(model(x,typ,passes,base).numpy())
    return np.concatenate(result)

def candidate_loss(variant,streams,weight_depth,passes):
    model,_=restore(variant,weight_depth)
    scores={}
    for s in streams:
        ix=planned_rows(s,192);y=s.answers(ix)
        for mode in PRIMARY[s.kind]:
            if not supported(s,mode):continue
            pred=network_output(s,ix,mode,model,passes)
            scores.setdefault((s.kind,mode),[]).append((s.db,s.person,s.ex,file_loss(y,pred,s.kind)))
    groups={k:group_stat(v) for k,v in scores.items()};by_kind={}
    for kind in ('motion','force'):
        m=[np.mean([r['value'] for r in cohort.values()]) for (key,_),cohort in groups.items() if key==kind]
        if m:by_kind[kind]=float(np.mean(m))
    score=float(np.mean([value/(5 if k=='motion' else 8) for k,value in by_kind.items()]))
    return dict(score=score,kinds=by_kind,scores={a+'_'+b:{db:r['value'] for db,r in co.items()} for (a,b),co in groups.items()})

def choose():
    from records import load_streams
    from train import VARIANTS
    roster=load_streams('development');decisions={}
    for name,(dbs,kind,_,_) in VARIANTS.items():
        wanted=('motion','force') if kind=='joint' else ('force',) if kind=='force' else ('motion',)
        files=[s for s in roster if s.db in dbs and s.kind in wanted]
        grid=[]
        for depth in (1,2,4):grid.append(dict(weight_depth=depth,passes=depth,**candidate_loss(name,files,depth,depth)))
        for k in (6,8):grid.append(dict(weight_depth=4,passes=k,**candidate_loss(name,files,4,k)))
        while grid[-1]['score']<min(x['score'] for x in grid[:-1])-.005:
            k=grid[-1]['passes']+4;grid.append(dict(weight_depth=4,passes=k,**candidate_loss(name,files,4,k)))
        lowest=min(x['score'] for x in grid)
        sel=min((v for v in grid if v['score']<=lowest+.001),key=lambda v:(v['passes'],v['score']))
        decisions[name]={'selected':sel,'grid':grid,'fit':sha(H/'model/fits'/name/'FIT.json')};print('selected',name,sel['passes'],round(sel['score'],5),flush=True)
    combined=min(('joint','inherited','autoregressive'),key=lambda n:decisions[n]['selected']['score'])
    save(H/'assessment/ARCHITECTURES.json',{'models':decisions,'combined':combined,'plan':sha(H/'model/CPU-AND-SELECTION-PLAN.json')})
class Banks:
    def __init__(self):
        choices=read(H/'assessment/ARCHITECTURES.json');self.primary=choices['combined'];self.nets={};self.linear={};self.velocity={}
        for k,v in choices['models'].items():
            sel=v['selected'];m,_=restore(k,sel['weight_depth']);self.nets[k]=(m,sel['passes'])
        for scope in ('old','pooled'):
            folder=H/'model/linear'/scope;info=read(folder/'FIT.json')
            if sha(folder/'ridge.npz')!=info['coefficients']:raise ValueError('Ridge coefficients changed')
            with np.load(folder/'ridge.npz',allow_pickle=False) as z:self.linear[scope]=dict(z)
            self.velocity[scope]=info['physical_window_and_damping']
    def attention(self,s,ids,mode,variant=None):
        m,p=self.nets[variant or self.primary];return network_output(s,ids,mode,m,p)
    def experts(self,s,ids,mode,scope='pooled'):
        if not supported(s,mode):raise ValueError('Requested sensors absent')
        zero=np.zeros((len(ids),3,18),'f4')
        vel=physical_forecast(s,ids,self.velocity[scope]) if mode in ('body','middle','body-muscle','all') else zero.copy()
        if mode=='middle':vel[:,:,list(set(range(18))-set(PIP))]=0
        bank=self.linear[scope][s.kind+'_'+mode]
        linear=ridge_predict(s,ids,mode,bank)
        net=self.attention(s,ids,mode,self.primary if scope=='pooled' else 'old')
        return np.stack((zero,vel,linear,net),axis=1)
if __name__=='__main__':
    import os
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS',3)));torch.set_num_interop_threads(1);choose()

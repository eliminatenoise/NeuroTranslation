"""Refit the source-only bird model with the archived fitting and tuning packets."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import load_file,save_file
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from bird_model import VocalForecaster,digest,SEEDS

HERE=Path(__file__).resolve().parent

def read_packets(name,manifest):
    p=HERE/(name+'.npz')
    if digest(p)!=manifest[name]:raise ValueError('The '+name+' packet differs from its recorded version.')
    with np.load(p,allow_pickle=False) as q:
        return {k:torch.from_numpy(q[k]) for k in ('neural','sound','y','anchor')},q['w']

@torch.no_grad()
def score(net,a,w):
    y=a['y'].numpy();v=[]
    for m in range(3):
        pred=[]
        for start in range(0,len(y),256):
            s=slice(start,start+256);mode=torch.full((len(y[s]),),m)
            pred.append(net(a['neural'][s],a['sound'][s],mode,a['anchor'][m,s]).numpy())
        e=abs(np.concatenate(pred)-y)
        v.append(.7*float(w@e[:,:8].mean(1))+.3*float(w@e[:,8:].mean(1)))
    return float(np.mean(v))

def fit(kind,seed,dest,threads):
    spec=json.loads((HERE/'TRAINING.json').read_bytes());dest.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(threads);torch.set_num_interop_threads(1);torch.set_float32_matmul_precision('highest');torch.manual_seed(seed)
    tr,w=read_packets('fit',spec);val,v=read_packets('tune',spec);net=VocalForecaster()
    if kind=='transfer':
        path=HERE/'starting-grasp.safetensors'
        if digest(path)!=spec['starting_grasp']:raise ValueError('Starting grasp weights differ.')
        old=load_file(str(path));state=net.state_dict()
        for n in state:
            if n=='times' or n.startswith(('blocks.','norm.')):state[n]=old[n]
        net.load_state_dict(state)
    opt=torch.optim.AdamW(net.parameters(),lr=.0005,weight_decay=.001,foreach=False)
    rng=np.random.default_rng(seed);cdf=w.cumsum();cdf[-1]=1.;step=chosen=stalled=0
    best=anchor=score(net,val,v);report=[{'step':0,'score':best}];file=dest/'weights.safetensors'
    def save():save_file({k:t.detach().contiguous() for k,t in net.state_dict().items()},str(file))
    save()
    while stalled<4:
        for _ in range(160):
            step+=1;ix=torch.as_tensor(np.searchsorted(cdf,rng.random(96)));mode=torch.as_tensor(rng.integers(0,3,96))
            opt.param_groups[0]['lr']=.0005/(1+step/3000);opt.zero_grad(set_to_none=True)
            preds=net(tr['neural'][ix],tr['sound'][ix],mode,tr['anchor'][mode,ix])
            e=F.smooth_l1_loss(preds,tr['y'][ix],beta=.25,reduction='none')
            (.7*e[:,:8].mean()+.3*e[:,8:].mean()).backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1,error_if_nonfinite=True);opt.step()
        current=score(net,val,v);report.append({'step':step,'score':current})
        if current<best:best=current;chosen=step;save()
        if best<anchor*.995:anchor=best;stalled=0
        else:stalled+=1
    result={'start':kind,'seed':seed,'selected_step':chosen,'updates':step,'validation':best,'weights':digest(file),'history':report}
    (dest/'fit.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('--start',choices=('scratch','transfer'),required=True)
    p.add_argument('--seed',type=int,default=241);p.add_argument('--output',type=Path,required=True);p.add_argument('--threads',type=int,default=4)
    a=p.parse_args();print(json.dumps(fit(a.start,a.seed,a.output,a.threads)))

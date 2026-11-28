"""Repeat the shared and source-specific compact fits on the published fitting packets."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
import torch
from safetensors.torch import load_file,save_file

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from joint_arch import MotorTransformer
from recording import GROUPS

SEED=202611295
DRAWS=(18,18,36,18,18)
SOURCE_WEIGHTS=np.array([1/6,1/6,1/3,1/6,1/6])
TASK_WEIGHTS=({'muscle':.7,'events':.3},{'muscle':.7,'events':.3},{'muscle':.7,'grip':.15,'wrist':.15},
              {'song':.7,'events':.3},{'song':.7,'population':.3})


def digest(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()


def group_loss(guess,target,observed,domain):
    error=torch.nn.functional.smooth_l1_loss(guess,target,beta=.25,reduction='none')
    parts=[];masses=[]
    for key,(lo,hi) in GROUPS[domain].items():
        mask=observed[:,lo:hi];n=mask.sum(1)
        parts.append((error[:,lo:hi]*mask).sum(1)/n.clamp_min(1))
        masses.append((n>0)*TASK_WEIGHTS[domain][key])
    weights=torch.stack(masses,1);value=torch.stack(parts,1);denom=weights.sum(1)
    return ((weights*value).sum(1)/denom.clamp_min(1e-9))[denom>0].mean()


def fit(folder,destination,updates,threads,seed):
    if min(updates,threads)<1:raise ValueError('Updates and threads must be positive.')
    spec=json.loads((folder/'TRAINING.json').read_bytes())
    torch.set_num_threads(threads);torch.set_num_interop_threads(1);torch.set_float32_matmul_precision('highest')
    samples=[]
    for domain in range(5):
        path=folder/f'fit-{domain}.npz'
        if digest(path)!=spec['files'][path.name]:raise ValueError('Unexpected fitting packet '+path.name)
        with np.load(path,allow_pickle=False) as q:
            row={k:torch.from_numpy(q[k]) for k in ('n','b','pop','y','mask','anchor')}
            weight=q['w'].astype(float);row['draw_weight']=weight/weight.sum()
        samples.append(row)
    initial=folder.parent/'weights'/'initial_shared.safetensors'
    if digest(initial)!=spec['initial_weights']:raise ValueError('The starting weights differ.')
    shared=MotorTransformer();shared.load_state_dict(load_file(str(initial)))
    isolated=torch.nn.ModuleList(deepcopy(shared) for _ in range(5))
    opt=torch.optim.AdamW(shared.parameters(),lr=.0003,weight_decay=.001,foreach=False)
    independent=torch.optim.AdamW(isolated.parameters(),lr=.0003,weight_decay=.001,foreach=False)
    destination.mkdir(parents=True,exist_ok=False)
    rng=np.random.default_rng(seed)
    for step in range(1,updates+1):
        groups=[];targets=[]
        for d,(row,n) in enumerate(zip(samples,DRAWS,strict=True)):
            draw=torch.from_numpy(rng.choice(len(row['draw_weight']),n,p=row['draw_weight']))
            mode=torch.from_numpy(rng.integers(0,3,n))
            groups.append((d,row['n'][draw],row['b'][draw],row['pop'][draw],mode,row['anchor'][mode,draw]))
            targets.append((row['y'][draw],row['mask'][draw]))
        for optimizer in (opt,independent):
            optimizer.zero_grad(set_to_none=True);optimizer.param_groups[0]['lr']=.0003/(1+step/4000)
        joint=shared(groups)
        each=[net([group])[0] for net,group in zip(isolated,groups,strict=True)]
        for predictions,network,optimizer in ((joint,shared,opt),(each,isolated,independent)):
            loss=sum(SOURCE_WEIGHTS[i]*group_loss(value,*targets[i],i) for i,value in enumerate(predictions))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(network.parameters(),1,error_if_nonfinite=True)
            optimizer.step()
    files={}
    for name,model in [('shared',shared),*((f'isolated-{i}',m) for i,m in enumerate(isolated))]:
        path=destination/(name+'.safetensors')
        save_file({k:v.detach().cpu().contiguous() for k,v in model.state_dict().items()},str(path));files[name]=digest(path)
    receipt=dict(updates=updates,seed=seed,threads=threads,initial_weights=spec['initial_weights'],
                 training_manifest=digest(folder/'TRAINING.json'),files=files)
    (destination/'fit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=HERE)
    parser.add_argument('--output',type=Path,required=True,help='A new directory for fitted weights.')
    parser.add_argument('--updates',type=int,default=750,help='The public shared checkpoint used update 750.')
    parser.add_argument('--threads',type=int,default=8);parser.add_argument('--seed',type=int,default=SEED)
    a=parser.parse_args()
    print(json.dumps(fit(a.data,a.output,a.updates,a.threads,a.seed),indent=2))

if __name__=='__main__':main()

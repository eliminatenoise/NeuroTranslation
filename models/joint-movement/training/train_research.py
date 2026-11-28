"""Continue the released recurrent movement fit using source-balanced recording blocks."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import torch
from safetensors.torch import load_file,save_file

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from movement import JointMovement,verified
from research import ResearchBackbone
from contexts import context_blocks
from feedback import current_measurements
from master import MasterAdamW
from train import group_loss,SOURCE_WEIGHTS


def digest(path):
    with Path(path).open('rb') as f:return file_digest(f,'sha256').hexdigest()


def recordings(folder):
    spec=json.loads((folder/'TRAINING.json').read_bytes())
    available=[]
    for d in range(5):
        path=verified(folder,f'fit-{d}.npz',spec['files'][f'fit-{d}.npz'])
        with np.load(path,allow_pickle=False) as f:
            row={k:f[k] for k in ('n','b','pop','anchor','y','mask','time','trial','rid','w','last','last_events')}
        row['events']=row.pop('last_events')
        available.append(row)
    return available


def samples(row,scale,domain,mode,rng):
    record_ids=np.unique(row['rid'])
    mass=[row['w'][row['rid']==j].sum() for j in record_ids]
    rec=int(rng.choice(record_ids,p=mass/np.sum(mass)))
    ids=np.flatnonzero(row['rid']==rec)
    current={k:row[k][ids] for k in ('n','b','pop','trial','time','last','events')}
    tokens,mapping=context_blocks(domain,current)
    eligible=row['mask'][ids].any(1)
    weights=row['w'][ids]*eligible
    blocks=np.unique(mapping.numpy())
    visible=((tokens['n_seen']&(mode!=1))|(tokens['b_seen']&(mode!=0))).any(1).numpy()
    weight=np.array([weights[mapping.numpy()==b].sum() if visible[b] else 0. for b in blocks])
    if weight.sum()==0:raise ValueError('The source recording has no observed training block in the requested mode.')
    source_block=int(rng.choice(blocks,p=weight/weight.sum()))
    candidates=np.flatnonzero((mapping.numpy()==source_block)&eligible)
    selected=rng.choice(candidates,size=48,replace=len(candidates)<48)
    ix=ids[selected]
    small={k:current[k][selected] for k in ('last','events','time')}
    physical,present,rest=current_measurements(domain,small,scale['y_mean'],scale['y_sd'])
    a=torch.from_numpy
    data=(domain,a(row['n'][ix]),a(row['b'][ix]),a(row['pop'][ix]),a(row['anchor'][:,ix]),a(physical),a(present),a(rest))
    return {k:v[source_block:source_block+1] for k,v in tokens.items()},data,a(row['y'][ix]),a(row['mask'][ix])


def write_snapshot(destination,step,head,parameters,master,opt,binding):
    final=destination/('step-'+str(step))
    with TemporaryDirectory(dir=destination) as tmp:
        stage=Path(tmp)/'fit';stage.mkdir()
        for name,values in [('head',head.state_dict()),('native',parameters)]:
            save_file({k:p.detach().cpu().contiguous() for k,p in values.items()},str(stage/(name+'.safetensors')))
        torch.save(dict(master={k:v.detach().cpu() for k,v in master.copies.items()},
                        native_optimizer=master.optimizer.state_dict(),head_optimizer=opt.state_dict()),stage/'optimizer.pt')
        files={n:digest(stage/n) for n in ('native.safetensors','head.safetensors','optimizer.pt')}
        info={**binding,'step':step,'files':files,'precision':master.readback()}
        (stage/'ADAPTATION.json').write_text(json.dumps(info,indent=2)+'\n')
        stage.rename(final)
    return final


def run(a):
    import fcntl
    if min(a.steps,a.threads,a.passes)<1:raise ValueError('Steps, threads and passes must be positive.')
    folder=a.model.resolve();training=a.data.resolve();dest=a.output.resolve()
    if a.resume is None:dest.mkdir(parents=True,exist_ok=False)
    else:dest.mkdir(parents=True,exist_ok=True)
    with (dest/'fit.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        rt=JointMovement(folder,a.base,a.threads)
        spec=rt.spec
        for n,h in spec['research']['files'].items():verified(folder,n,h)
        native=ResearchBackbone(folder,a.base,spec,a.threads)
        params={k:native.named[k] for k in native.original}
        current=spec['research']['methods']['native']
        saved=load_file(str(folder/current['state']))
        previous=Path(a.resume).resolve() if a.resume else None
        binding=dict(starting_model=digest(folder/'MODEL.json'),data=digest(training/'TRAINING.json'),
                     pass_count=a.passes,seed=a.seed,native_learning_rate=a.native_lr,head_learning_rate=a.head_lr)
        old=None;first=0
        if previous:
            old=json.loads((previous/'ADAPTATION.json').read_bytes())
            if any(old.get(k)!=v for k,v in binding.items()):raise ValueError('Resume configuration or source data differ from the saved fit.')
            for n,h in old['files'].items():verified(previous,n,h)
            saved=load_file(str(previous/'native.safetensors'));first=old['step']
        with torch.no_grad():
            for k,p in params.items():native._copy(k,saved[k]);p.requires_grad_(True)
        head=native.heads['native'].train()
        if previous:head.load_state_dict(load_file(str(previous/'head.safetensors')))
        master=MasterAdamW(params,lr=a.native_lr)
        optimizer=torch.optim.AdamW(head.parameters(),lr=a.head_lr,foreach=False,weight_decay=0.)
        if previous:
            checkpoint=torch.load(previous/'optimizer.pt',map_location='cpu',weights_only=True)
            with torch.no_grad():
                for k,v in master.copies.items():v.copy_(checkpoint['master'][k])
            master.optimizer.load_state_dict(checkpoint['native_optimizer']);optimizer.load_state_dict(checkpoint['head_optimizer'])
        anchors=rt.network('anchor',0).requires_grad_(False)
        data=recordings(training);final=first+a.steps
        for step in range(first+1,final+1):
            master.zero_grad();optimizer.zero_grad(set_to_none=True);losses=[]
            for d,r in enumerate(data):
                mode=(step+2*d)%3;rng=np.random.default_rng(a.seed+31*step+d)
                ctx,rows,y,mask=samples(r,rt.scales[d],d,mode,rng)
                modes=torch.full((len(y),),mode,dtype=torch.long)
                with torch.no_grad():
                    comp=anchors.candidates([rows])[0]
                    base,near,_=anchors.blend(d,modes,comp)
                present=(ctx['n_seen']&(mode!=1))|(ctx['b_seen']&(mode!=0))
                if not present.any():raise ValueError('The sampled context lost its requested measurements.')
                state=native.bridge(native.base,ctx,torch.tensor([0]),torch.tensor([mode]),a.passes)
                delta=head(state,near,torch.full_like(modes,d),modes,y.shape[1])
                loss=group_loss(base+delta,y,mask,d)+.001*delta.square().mean()
                (float(SOURCE_WEIGHTS[d])*loss).backward();losses.append(float(loss.detach()))
            if not losses:raise ValueError('The selected source batch had no admissible observations.')
            torch.nn.utils.clip_grad_norm_(list(params.values()),1,error_if_nonfinite=True)
            torch.nn.utils.clip_grad_norm_(head.parameters(),1,error_if_nonfinite=True)
            master.step();optimizer.step()
            folder_out=write_snapshot(dest,step,head,params,master,optimizer,binding)
            print(json.dumps(dict(step=step,source_losses=losses,checkpoint=str(folder_out))),flush=True)


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--model',type=Path,default=HERE.parent);p.add_argument('--base',type=Path,required=True)
    p.add_argument('--data',type=Path,required=True,help='training folder from the joint training download.')
    p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',type=Path,help='A complete step directory from this trainer.')
    p.add_argument('--steps',type=int,default=1);p.add_argument('--passes',type=int,default=5)
    p.add_argument('--threads',type=int,default=4);p.add_argument('--seed',type=int,default=2026112907)
    p.add_argument('--native-lr',type=float,default=.00001);p.add_argument('--head-lr',type=float,default=.00018)
    a=p.parse_args()
    if not np.isfinite([a.native_lr,a.head_lr]).all() or min(a.native_lr,a.head_lr)<=0:p.error('Learning rates must be finite and positive.')
    run(a)
if __name__=='__main__':main()

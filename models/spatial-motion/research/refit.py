"""Fit one spatial network with an optional electrical input and compare matched configurations."""
from collections import defaultdict
from pathlib import Path
import sys,time,os
import numpy as np
import torch
from safetensors.torch import load_file,save_file
from support import S,MODEL,sha,read,write
from spatial_model import SpatialMotion,muscle_features
SITES=('CMU','Georgia','Overground');SEED=2026112909

def dataset(role,sites=SITES):
    chunks=[];catalog=[];wparts=[];offset=0
    for site in sites:
        rec=read(S/f'WINDOWS-{site}-{"check" if role=="check" else "source"}.json')
        info=rec['archives'][role];path=S/'examples'/info['file'];assert sha(path)==info['sha256']
        with np.load(path) as z:d={k:z[k] for k in z.files}
        entries={r['idx']:r for r in rec['clips'] if r['role']==role}
        groups=defaultdict(lambda:defaultdict(list))
        for idx,e in entries.items():groups[e['group']][e['condition']].append(idx)
        local_clip=d['clip'];keys=local_clip.astype(int)*6+d['joint']//2
        counts=np.bincount(keys,minlength=(int(local_clip.max())+1)*6).reshape(-1,6)
        wkey=np.zeros_like(counts,dtype=float)
        for g,conditions in groups.items():
            for condition,ids in conditions.items():
                for idx in ids:
                    available=counts[idx]>0
                    wkey[idx,available]=1/(len(sites)*len(groups)*len(conditions)*len(ids)*available.sum()*counts[idx,available])
        wparts.append(wkey.ravel()[keys])
        mapping={k:offset+n for n,k in enumerate(sorted(entries))}
        lut=np.array([mapping.get(n,-1) for n in range(len(counts))]);d['clip']=lut[local_clip].astype(np.int32)
        catalog.extend([dict(site=site,**entries[k]) for k in sorted(entries)]);offset+=len(entries)
        chunks.append(d)
    out={k:np.concatenate([d[k] for d in chunks]) for k in chunks[0]}
    out['w']=np.concatenate(wparts);out['w']/=out['w'].sum()
    med=read(S/'MUSCLE-SCALE.json')['median_volts']
    out['m']=muscle_features(out.pop('rms'),med,out['joint'])
    return out,catalog

def init():
    base=S/'initial.safetensors';assert sha(base)==read(Path(__file__).parent/'cohort.json')['prior_weights']
    model=SpatialMotion(np.zeros((6,20)))
    missing=model.load_state_dict(load_file(str(base)),strict=False)
    assert missing.missing_keys==['muscle_projection.weight'] and not missing.unexpected_keys
    return model

def tensors(d,device):
    return {k:torch.as_tensor(d[k],device=device,dtype=torch.long if k=='joint' else torch.float32)
            for k in ('f','v','joint','m','y','endpoint')}

def ridge(d,lam):
    out=[]
    for k in range(6):
        mask=d['joint']//2==k
        x=d['v'][mask].reshape(-1,20,3).transpose(0,2,1).reshape(-1,20).astype(float)
        w=np.repeat(d['w'][mask],3);y=(d['y'][mask].astype(float)+d['endpoint'][mask])*.5
        out.append(np.linalg.solve(x.T@(x*w[:,None])+lam*np.eye(20),x.T@(y.ravel()*w)))
    return np.array(out,dtype=np.float32).reshape(6,5,4)

def linear(r,d):
    return (d['v']*r[d['joint']//2,:,:,None]).sum((1,2))

def quality(d,guesses):
    return sum(np.linalg.norm(guesses-d[k],axis=-1)@d['w'] for k in ('y','endpoint'))/2

@torch.no_grad()
def infer(model,t,mode='real'):
    model.eval();out=[]
    for i in range(0,len(t['f']),512):
        a=slice(i,i+512);m=t['m'][a] if mode!='absent' else None
        if mode=='rotated':
            m=torch.cat((m[:,:,:8].roll(1,2),m[:,:,8:16].roll(1,2),m[:,:,16:]),2)
        out.append(model(t['f'][a],t['v'][a],t['joint'][a],m).cpu().numpy())
    return np.concatenate(out)

def update(model,opt,t,ids,keep):
    opt.zero_grad(set_to_none=True);m=t['m'][ids]*keep
    g=model(t['f'][ids],t['v'][ids],t['joint'][ids],m)
    loss=sum(((g-t[n][ids]).square().sum(-1)+.000025).sqrt().mean() for n in ('y','endpoint'))/2
    loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()

def clocks(device):
    if device=='cuda':torch.cuda.synchronize()
    return time.monotonic()

def bench(device,threads):
    set_threads(threads);torch.manual_seed(SEED)
    site='Overground';p=S/'examples'/f'{site}-fit.npz'
    with np.load(p) as z:d={k:z[k][:2304] for k in ('f','v','joint','y','endpoint','rms')}
    d['m']=muscle_features(d.pop('rms'),read(S/'MUSCLE-SCALE.json')['median_volts'],d['joint'])
    model=init().to(device);t=tensors(d,device);opt=torch.optim.AdamW(model.parameters(),lr=.0004,foreach=False)
    rng=np.random.default_rng(SEED);dur=[]
    for block in range(5):
        st=clocks(device)
        for step in range(9):
            ids=torch.as_tensor(rng.integers(len(d['f']),size=128),device=device)
            keep=torch.as_tensor(rng.random((128,1,1))>.5,device=device)
            update(model,opt,t,ids,keep)
        dur.append(clocks(device)-st)
    guess=infer(model,t)
    dest=S/'timings';dest.mkdir(exist_ok=True)
    with (dest/f'{device}-{threads}.npz').open('xb') as f:np.savez(f,guess=guess,seconds=dur)
    print(device,threads,dur,flush=True)

def set_threads(n):
    torch.set_num_threads(n);torch.set_num_interop_threads(1);torch.set_float32_matmul_precision('highest')

def choose_route():
    results=[];ref=np.load(S/'timings/cpu-1.npz')['guess']
    for q in sorted((S/'timings').glob('*.npz')):
        with np.load(q) as z:
            diff=z['guess']-ref;v=float(np.max(abs(diff)));rms=float(np.mean(diff*diff)**.5);t=float(np.median(z['seconds'][1:]))
        results.append(dict(name=q.stem,median_nine_updates_s=t,max_abs=v,rms=rms,passes=v<=.0001 and rms<=.00001))
    route=min((r for r in results if r['passes']),key=lambda r:r['median_nine_updates_s'])
    dev,nt=route['name'].split('-')
    write(S/'ROUTE.json',dict(device=dev,threads=int(nt),scores=results,protocol=sha(S/'PROTOCOL.json'),precision='FP32; fixed 45 updates from identical model, indices and masks. GPU work uses ROCm through PyTorch. No manual kernel dimensions.'))

def train():
    route=read(S/'ROUTE.json');device=route['device'];set_threads(route['threads']);torch.manual_seed(SEED)
    d,_=dataset('fit');val,_=dataset('tune');t=tensors(d,device);v=tensors(val,device)
    model=init().to(device);opt=torch.optim.AdamW(model.parameters(),lr=.00045,foreach=False,weight_decay=.001)
    save=S/'fit';save.mkdir(exist_ok=True)
    path=save/'spatial-motion.safetensors';linear_path=save/'linear.npy';resume=save/'continuation.pt'
    rng=np.random.default_rng(SEED);cw=d['w'].cumsum();cw[-1]=1.
    if resume.exists():
        st=torch.load(resume,map_location=device,weights_only=False);assert st['sources']==sources_identity()
        model.load_state_dict(st['model']);opt.load_state_dict(st['opt']);rng.bit_generator.state=st['rng']
        step,best,beststep,anchor,no_gain,hist=[st[k] for k in ('step','best','beststep','anchor','no_gain','hist')]
        grid=st['grid'];lr_choice=st['lr_choice']
    else:
        grid={};candidates={}
        for lam in (.000005,.00005,.0005):
            rg=ridge(d,lam);candidates[str(lam)]=rg;grid[str(lam)]=float(quality(val,linear(rg,val)))
        lr_choice=min(grid,key=grid.get);np.save(linear_path,candidates[lr_choice])
        best=float(quality(val,infer(model,v,'real')));anchor=best;beststep=step=no_gain=0
        hist=[dict(step=0,score=best,no_gain=0)];save_file({k:x.cpu().contiguous() for k,x in model.state_dict().items()},str(path))
    while no_gain<4:
        model.train()
        for _ in range(500):
            step+=1;opt.param_groups[0]['lr']=.00045/(1+step/5000)
            ids=np.searchsorted(cw,rng.random(128));keep=rng.random((128,1,1))>=.5
            update(model,opt,t,torch.as_tensor(ids,device=device),torch.as_tensor(keep,device=device))
        real=float(quality(val,infer(model,v)));absent=float(quality(val,infer(model,v,'absent')));score=(real+absent)*.5
        if score<best:
            best=score;beststep=step;tmp=save/'next.safetensors';save_file({k:x.detach().cpu().contiguous() for k,x in model.state_dict().items()},str(tmp));tmp.replace(path)
        if best<anchor*.995:anchor=best;no_gain=0
        else:no_gain+=1
        hist.append(dict(step=step,score=score,real=real,missing=absent,no_gain=no_gain))
        state=dict(model=model.state_dict(),opt=opt.state_dict(),rng=rng.bit_generator.state,step=step,best=best,beststep=beststep,anchor=anchor,no_gain=no_gain,
                   hist=hist,grid=grid,lr_choice=lr_choice,sources=sources_identity())
        tmp=resume.with_suffix('.tmp');torch.save(state,tmp);tmp.replace(resume)
        print(step,beststep,round(score,7),no_gain,flush=True)
    write(save/'FIT.json',dict(sources=sources_identity(),route=sha(S/'ROUTE.json'),source_fit_n=len(d['joint']),source_tune_n=len(val['joint']),
         weights=sha(path),linear_sha256=sha(linear_path),normalization=sha(S/'MUSCLE-SCALE.json'),tuning=hist,selected_updates=beststep,performed_updates=step,
         objective='Mean normalized 3D endpoint and movement error, with real and missing optional signals equally weighted',
         coefficients=int(model.ridge.numel()),trainable=sum(p.numel() for p in model.parameters()),ridge_grid=grid,selected_ridge_lambda=lr_choice,external_targets_read=0))

def sources_identity():
    return {**{n:sha(S/n) for n in ['PROTOCOL.json','MUSCLE-SCALE.json']+['WINDOWS-'+k+'-source.json' for k in SITES]},
            'fit':sha(__file__),'model':sha(MODEL/'spatial_model.py'),'features':sha(MODEL/'pose_features.py')}

if __name__=='__main__':
    import argparse
    arg=argparse.ArgumentParser(description=__doc__);arg.add_argument('--prior',type=Path,required=True)
    arg.add_argument('--threads',type=int,default=8);arg.add_argument('--device',choices=('cpu','cuda'),default='cpu')
    args=arg.parse_args()
    if args.threads<1:arg.error('Threads must be positive.')
    from support import lock
    with lock('fit'):
        expected=read(Path(__file__).parent/'cohort.json')['prior_weights'];assert sha(args.prior)==expected
        target=S/'initial.safetensors';S.mkdir(parents=True,exist_ok=True)
        if target.exists():assert sha(target)==expected
        else:
            import shutil
            temp=target.with_suffix('.tmp');shutil.copyfile(args.prior,temp);assert sha(temp)==expected;temp.replace(target)
        write(S/'ROUTE.json',{'device':args.device,'threads':args.threads})
        if (S/'fit/FIT.json').exists():
            done=read(S/'fit/FIT.json')
            assert done['sources']==sources_identity() and done['route']==sha(S/'ROUTE.json') and done['weights']==sha(S/'fit/spatial-motion.safetensors')
            print('Existing verified checkpoint',done['weights'])
        else:train()

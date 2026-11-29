"""Run the hand model on a single regularly sampled motion or force recording."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import torch
from safetensors.torch import load_file
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'training/model'),str(HERE/'training/assessment'),str(HERE/'training')]
from records import LEADS,MODES,OUTS,Stream,flags,normal_acc,normal_emg,read,sha
from network import HistoryNet
from train import anchor
from linear import predict as linear_output,physical_forecast
from mixture import apply,fixed,arrival_tables

def checked(path,expected):
    if sha(path)!=expected:raise ValueError('File fingerprint differs for '+str(path))
    return path

def open_stream(path,kind,through=None):
    with np.load(path,allow_pickle=False) as source:
        v=np.array(source['values'],dtype='f4',copy=True)
        if v.ndim!=2 or v.shape[1] not in (len(OUTS[kind]),18):raise ValueError('Expected one row per 50 ms bin and 12 angles or 6 force levels.')
        if v.shape[1]!=18:
            padded=np.full((len(v),18),np.nan,'f4');padded[:,OUTS[kind]]=v;v=padded
        if 'bin_ms' in source and float(source['bin_ms'])!=50:raise ValueError('Expected 50 ms bins.')
        total_rows=len(v)
        if through is not None:
            if through<9 or through>=len(v):raise ValueError('Selected final observation is outside the recording.')
            v=v[:through+1]
        n=len(v)
        if 'endpoint' in source:
            clock=source['endpoint']
            if clock.ndim!=1 or len(clock)!=total_rows or not np.issubdtype(clock.dtype,np.number) or np.iscomplexobj(clock):
                raise ValueError('Provide one numerical endpoint per observation bin.')
            times=clock[:n]
            if not np.isfinite(times).all():raise ValueError('Observation endpoints must be finite.')
            steps=np.diff(times.astype('f8'))
            if len(steps) and (steps[0]<=0 or not np.allclose(steps,steps[0],rtol=1.e-8,atol=0)):
                raise ValueError('Observation bins must be equally spaced. Split a recording at a clock gap.')
        def sensors(name):
            x=np.asarray(source[name][:n],'f4') if name in source else np.empty((n,0),'f4')
            if x.ndim!=2 or len(x)!=n or np.isinf(x).any():raise ValueError('Invalid '+name+' rows.')
            return x
        muscle=sensors('muscle');acc=sensors('inertial')
        if muscle.shape[1]>16 or np.any(muscle<0) or acc.shape[1]%3:raise ValueError('Expected up to 16 nonnegative RMS channels and inertial axes in triples.')
    if np.isinf(v).any() or len(v)<10:raise ValueError('Provide at least ten 50 ms observations. Use NaN for a missing reading.')
    v[:,OUTS['motion' if kind=='force' else 'force']]=np.nan
    return Stream(0,0,0,v,normal_emg(muscle),normal_acc(acc),bool(muscle.shape[1]),bool(acc.shape[1]),kind)

def require_mode(s,mode):
    body,electric,inertial=flags(mode)
    if s.kind=='force' and mode=='middle':raise ValueError('Middle-joint input applies to motion.')
    if body and not np.isfinite(s.data[:,OUTS[s.kind]]).any():raise ValueError('Body observations are missing.')
    if electric and not s.has_emg and (mode!='all' or not body):raise ValueError('The requested muscle channels are missing.')
    if inertial and not s.has_acc and mode not in ('all','muscle-inertial'):raise ValueError('The requested inertial channels are missing.')
    if not body and not ((electric and s.has_emg) or (inertial and s.has_acc)):raise ValueError('All requested sensor channels are missing.')

def restore_compact(path,record):
    model=HistoryNet(autoregressive=record['autoregressive'])
    model.load_state_dict(load_file(str(checked(path,record['sha256']))))
    model.eval().requires_grad_(False)
    return model,record['passes']

@torch.inference_mode()
def network_output(model,passes,stream,ids,mode):
    out=[]
    for start in range(0,len(ids),512):
        block=ids[start:start+512]
        tokens=torch.from_numpy(stream.features(block,mode))
        task=torch.full((len(block),),int(stream.kind=='force'))
        out.append(model(tokens,task,passes,torch.from_numpy(anchor(stream,block,mode))).numpy())
    return np.concatenate(out)

def run(path,kind,mode,method,through,refit=None):
    cfg=read(HERE/'MODEL.json');stream=open_stream(path,kind,through);require_mode(stream,mode);ids=stream.issues()
    modelpath=HERE/'weights/attention.safetensors';sel=cfg['compact']
    if refit:
        sel=read(refit/'SELECTED.json')
        modelpath=refit/sel['file']
        if method not in ('attention','hold','physical','linear'):raise ValueError('Use attention for a new fit. Its mixtures need their own development errors.')
    key=kind+'_'+mode;out=OUTS[kind]
    result={'bin':ids,'time_ms':(ids+1)*50,'lead_ms':LEADS*50,'columns':np.asarray(cfg['joint_names'] if kind=='motion' else cfg['force_names'])}
    zero=np.zeros((len(ids),3,18),'f4')
    if method=='hold':pred=zero
    else:
        physical=physical_forecast(stream,ids,cfg['physical']) if flags(mode)[0] else zero.copy()
        if mode=='middle':
            physical[:,:,list(set(range(18))-{1,4,7,10})]=0
        if method=='physical':pred=physical
        else:
            with np.load(checked(HERE/'weights/ridge.npz',cfg['ridge_sha256']),allow_pickle=False) as coeff:
                linear=linear_output(stream,ids,mode,coeff[key])
            if method=='linear':pred=linear
            else:
                model,passes=restore_compact(modelpath,sel);net=network_output(model,passes,stream,ids,mode)
                if method=='attention':pred=net
                else:
                    if key not in cfg['mixtures']:raise ValueError('No fitted mixture for '+key+'. Choose attention or linear.')
                    route=cfg['mixtures'][key];prior=np.asarray(route['prior']);cube=np.stack((zero,physical,linear,net),axis=1)
                    if method=='fixed':pred=fixed(cube,prior)
                    else:
                        bucket=None
                        if mode=='muscle':
                            recent=stream.electric[ids[:,None]-np.arange(4)[None],21]
                            bucket=np.searchsorted([.05,.25],np.mean(np.abs(np.diff(recent.astype('f8'),axis=1)),axis=1))
                        groups,tabs=arrival_tables(cube,stream.data,ids,kind,activity=bucket)
                        pred,weights,counts=apply(cube,groups,tabs,prior,route['params']['full'],return_weights=True)
                        result.update(expert_weights=weights,earlier_outcomes=counts)
    result['change']=pred[:,:,out]
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--task',choices=('motion','force'),default='motion');p.add_argument('--mode',choices=MODES,default='all')
    p.add_argument('--method',choices=('adaptive','fixed','physical','hold','attention','linear'),default='adaptive')
    p.add_argument('--through-bin',type=int);p.add_argument('--refit',type=Path);p.add_argument('--threads',type=int,default=2)
    args=p.parse_args()
    if args.threads<1:p.error('Choose a positive thread count.')
    torch.set_num_threads(args.threads);torch.set_num_interop_threads(1)
    data=run(args.input or HERE/('example-'+args.task+'.npz'),args.task,args.mode,args.method,args.through_bin,args.refit)
    if args.output:np.savez_compressed(args.output,**data)
    else:
        print(json.dumps({'task':args.task,'method':args.method,'unit':'degree change' if args.task=='motion' else 'percentage-point change in sensor calibration span',
              'last_issue_time_ms':int(data['time_ms'][-1]),'lead_ms':data['lead_ms'].tolist(),'columns':data['columns'].tolist(),'change':data['change'][-1].round(5).tolist()},indent=2,allow_nan=False))
if __name__=='__main__':main()

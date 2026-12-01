"""Classify two possible movement cues in an annotated EEG run or a prepared example."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re

import numpy as np
from scipy.special import expit,logit
from safetensors.numpy import load_file
import torch

from calibrate import adjust
from cue_network import CueNet
from recordings import physionet_file,graz_file
from signal_math import cov_features,spect

ROOT=Path(__file__).resolve().parent
LABELS=(('left fist','right fist'),('both fists','both feet'))

def digest(p):
    with p.open('rb') as stream:return file_digest(stream,'sha256').hexdigest()

def read_input(path):
    if path.suffix.lower()=='.edf':
        data,_=physionet_file(path)
    elif path.suffix.lower()=='.mat':
        data,_=graz_file(path)
    elif path.suffix.lower()=='.npz':
        with np.load(path,allow_pickle=False) as z:data=dict(z)
    else:raise ValueError('Use a PhysioNet EDF, Graz MATLAB session or prepared NPZ example.')
    if 'kind' not in data:data['kind']=2*data['family']+data['imagery']
    n=len(data['onset'])
    if data['common'].shape!=(n,10,22,5) or data['cov'].shape!=(n,4,3,253) or data['valid'].shape!=(n,10) or data['kind'].shape!=(n,) or not np.isin(data['kind'],range(4)).all():
        raise ValueError('The recording does not match the shared 22-electrode layout.')
    return data

def load_checkpoint(path,config):
    if digest(path)!=config['sha256']:raise ValueError('The checkpoint differs from MODEL.json.')
    original=load_file(str(path))
    grouped={k:{n[len(k)+1:]:v for n,v in original.items() if n.startswith(k+'.')} for k in ('tangent','pooled','fists','bilateral')}
    networks={}
    for name in ('pooled','fists','bilateral'):
        arrays=grouped[name];net=CueNet(22)
        net.load_state_dict({k:torch.from_numpy(v.copy()) for k,v in arrays.items() if not k.startswith('scale.')})
        networks[name]=(net.eval(),arrays['scale.mean'],arrays['scale.sd'])
    return grouped['tangent'],networks

@torch.inference_mode()
def fixed(data,h,models):
    linear,networks=models;kind=np.asarray(data['kind'],int)
    known=data['valid'][:,:4+2*h].all(1)
    known&=np.isfinite(data['common'][:,:4+2*h]).all((1,2,3))
    known&=np.isfinite(data['cov'][:,[0,h]]).all((1,2,3))
    scores=np.full((len(kind),3),np.nan)
    for k in np.unique(kind[known]):
        ix=np.flatnonzero(known&(kind==k));pre=f'h{h}k{k}_'
        features=cov_features(data,ix,h,'tangent',linear[pre+'projection'])
        w=linear[pre+'coef']
        z=np.clip((features-linear[pre+'mean'])/linear[pre+'sd'],-8,8)
        scores[ix,0]=expit(z@w[:-1]+w[-1])
        sums=data['common'][ix,:4+2*h];base=sums[:,:4].mean(1,keepdims=True)
        a=np.concatenate((sums,sums-base),axis=2).reshape(len(ix),4+2*h,-1)
        for j,name in enumerate(('pooled','fists' if k<2 else 'bilateral'),1):
            net,mu,sd=networks[name]
            v=torch.from_numpy(np.clip((a-mu)/sd,-6,6).astype('f4'));kinds=torch.full((len(ix),),k,dtype=torch.long)
            scores[ix,j]=torch.cat([torch.sigmoid(net(x,c)) for x,c in zip(v.split(512),kinds.split(512))]).numpy()
    return .5*scores[:,0]+.25*scores[:,1]+.25*scores[:,2],scores

def check_support(source,target):
    if source.suffix.lower()==target.suffix.lower()=='.edf':
        a=re.fullmatch(r'S(\d+)R(\d+)\.edf',source.name);b=re.fullmatch(r'S(\d+)R(\d+)\.edf',target.name)
        if a and b and a[1]==b[1] and int(a[2])<int(b[2]) and (int(b[2])-int(a[2]))%4==0:return
    if (source.suffix.lower()==target.suffix.lower()=='.mat' and re.fullmatch(r'A\d+T\.mat',source.name)
            and source.name[:-5]==target.name[:-5] and target.name.endswith('E.mat')):return
    raise ValueError('Calibration needs an earlier run of the same participant and task, or that participant’s Graz T session before E.')

def apply_calibration(data,h,base,prior,earlier,weights,budget):
    output=base.copy();nlabels={}
    for k in np.unique(data['kind']):
        ix=np.flatnonzero((data['kind']==k)&np.isfinite(base))
        support=np.flatnonzero((prior['kind']==k)&np.isfinite(earlier))
        if not len(ix) or not len(support):continue
        support=support[np.lexsort((prior['onset'][support],prior['run'][support]))]
        if budget!='all':support=support[:int(budget)]
        pre=f'h{h}k{k}_'
        def coords(d,idx):
            x=spect(d['common'][idx],h)
            return np.clip((x-weights[pre+'mu'])/weights[pre+'sd'],-6,6)@weights[pre+'projection']
        method='bias' if budget=='4' else 'ridge_4'
        output[ix]=adjust(coords(prior,support),earlier[support],prior['y'][support],coords(data,ix),logit(np.clip(base[ix],1e-6,1-1e-6)),method)
        nlabels[str(k)]=len(support)
    return output,nlabels

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('recording',type=Path,nargs='?',default=ROOT/'example.npz')
    p.add_argument('--lead',type=int,choices=(1,2,3),default=2)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--support',type=Path,help='Earlier labelled recording from the same person.')
    p.add_argument('--labels',choices=('4','8','all'),default='all')
    p.add_argument('--model-folder',type=Path,default=ROOT,help='Folder containing MODEL.json, the selected weights and calibration.npz.')
    p.add_argument('--out',required=True,type=Path)
    args=p.parse_args()
    if args.threads<1:p.error('Choose a positive thread count.')
    torch.set_num_threads(args.threads)
    directory=args.model_folder;config=json.loads((directory/'MODEL.json').read_text())
    model=load_checkpoint(directory/config['checkpoint'],config);data=read_input(args.recording)
    base,pieces=fixed(data,args.lead,model);adapted=None;cal={}
    if args.support:
        check_support(args.support,args.recording);support=read_input(args.support)
        prior,_=fixed(support,args.lead,model)
        if digest(directory/'calibration.npz')!=config['calibration_sha256']:raise ValueError('Calibration file differs from MODEL.json.')
        with np.load(directory/'calibration.npz',allow_pickle=False) as z:adapted,cal=apply_calibration(data,args.lead,base,support,prior,dict(z),args.labels)
    rows=[]
    for i,value in enumerate(base):
        k=int(data['kind'][i]);record={'cue_onset_s':float(data['onset'][i]),'task':'imagery' if k%2 else 'movement','choices':LABELS[k//2],'available':bool(np.isfinite(value))}
        if 'run' in data:
            record['run_block_index' if args.recording.suffix.lower()=='.mat' else 'run_number']=int(data['run'][i])
        if 'person' in data:record['participant']=int(data['person'][i])
        if args.recording.suffix.lower()=='.mat':record['session']=args.recording.stem[-1]
        if record['available']:
            record['probability_second_option']=float(value)
            record['component_probabilities']=dict(zip(('covariance','combined_attention','task_specific_attention'),map(float,pieces[i])))
            if adapted is not None:record['calibrated_probability_second_option']=float(adapted[i])
        rows.append(record)
    result={'lead_s':args.lead,'recording':args.recording.name,'meaning':'Probability of the second displayed instruction within this known pair. Physical movement was unmeasured.','earlier_label_counts':cal,'forecasts':rows}
    args.out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print('Saved',len(rows),'cue forecasts to',args.out)
if __name__=='__main__':main()

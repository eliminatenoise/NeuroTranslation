"""Forecast muscle, hand, electrode or birdsong measurements from their recorded histories."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from threading import RLock

import numpy as np
import torch
from safetensors.torch import load_file

from joint_arch import MotorTransformer
from adaptive_arch import AdaptiveMotor
from native_arch import NativeCorrection
from recording import SOURCES, MODES, GROUPS, load_recording, report_values
from contexts import context_blocks, cheap_states
from feedback import current_measurements, correct

HERE=Path(__file__).resolve().parent
METHODS=('shared','selected','linear','isolated','initial_shared','anchor','trained_anchor','replay_shared',
         'replay_anchor','replay_trained','cheap_context','frozen_native','native','positive_native','mean','clock')


def verified(folder,name,digest):
    p=folder/name
    with p.open('rb') as f:
        if file_digest(f,'sha256').hexdigest()!=digest:
            raise ValueError('File fingerprint differs for '+name)
    return p


class JointMovement:
    def __init__(self, folder=HERE, base_folder=None, threads=4, adaptation=None, compact_fit=None):
        self.folder=Path(folder);self.base_folder=base_folder
        if type(threads) is not int or threads<1:
            raise ValueError('CPU threads must be a positive integer.')
        self.threads=threads
        self.adaptation=adaptation
        if adaptation is not None and compact_fit is not None:
            raise ValueError('Choose one additional compact or native checkpoint per model instance.')
        self.compact_fit=Path(compact_fit) if compact_fit is not None else None
        self.fit_record=None
        self.spec=json.loads((self.folder/'MODEL.json').read_bytes())
        for n,h in self.spec['files'].items(): verified(self.folder,n,h)
        if self.compact_fit is not None:
            self.fit_record=json.loads((self.compact_fit/'fit.json').read_bytes())
            names={'shared',*(f'isolated-{i}' for i in range(len(SOURCES)))}
            if (set(self.fit_record.get('files',{}))!=names or type(self.fit_record.get('updates')) is not int
                    or self.fit_record['updates']<1):
                raise ValueError('Supply a complete fit directory from training/train.py.')
            initial=self.fit_record.get('initial_weights')
            if initial is not None and initial!=self.spec['files']['weights/initial_shared.safetensors']:
                raise ValueError('This compact fit used a different starting checkpoint.')
        self.scales=[]
        for source in SOURCES:
            with np.load(self.folder/'scales'/f'{source}.npz',allow_pickle=False) as f:
                self.scales.append({k:f[k] for k in f.files})
        self.models={};self.backbone=None;self.lock=RLock()

    def network(self,kind,d):
        name=f'isolated-{d}' if kind=='isolated' else kind
        if name not in self.models:
            if kind in ('anchor','trained_anchor'):model=AdaptiveMotor()
            elif kind=='cheap_context':model=NativeCorrection(self.spec['cheap_width'])
            else:model=MotorTransformer()
            if self.compact_fit is not None and name in self.fit_record['files']:
                path=verified(self.compact_fit,name+'.safetensors',self.fit_record['files'][name])
                state=load_file(str(path))
                expected=model.state_dict()
                if set(state)!=set(expected) or any(state[k].dtype!=p.dtype or state[k].shape!=p.shape
                       or not torch.isfinite(state[k]).all() for k,p in expected.items()):
                    raise ValueError('Compact weights do not match the published architecture.')
            else:
                state=load_file(str(self.folder/'weights'/(name+'.safetensors')))
            model.load_state_dict(state)
            self.models[name]=model.eval()
        return self.models[name]

    @torch.inference_mode()
    def values(self,recording,mode='combined',method='shared',passes=None):
        with self.lock:
            return self._values(recording,mode,method,passes)

    def _values(self,record,mode,method,passes):
        if method not in METHODS:raise ValueError('Unknown forecast method.')
        if self.adaptation is not None and method!='native':
            raise ValueError('Use the native method to run an additional Research Edition fit.')
        if self.compact_fit is not None and method not in ('shared','isolated'):
            raise ValueError('Choose shared or isolated when using a compact fit directory.')
        if mode not in MODES or record.get('source') not in SOURCES:raise ValueError('Unknown source or input mode.')
        d=SOURCES.index(record['source']);s=self.scales[d];mean,sd=s['y_mean'],s['y_sd'];size=len(mean)
        src=load_recording(record,s,mode);length=len(src['time']);groups=GROUPS[d]
        rules=(self.spec['selection'][str(d)][mode] if method=='selected' else
               {key:method if method in ('mean','clock') else method+'_'+mode for key in groups})
        depth=self.spec['passes'] if passes is None else passes
        if type(depth) is not int or depth<1:raise ValueError('Supply a positive whole number of recurrent passes.')
        phys,avail,zero=current_measurements(d,src,mean,sd)
        n,b,p,a=[torch.from_numpy(src[k]) for k in ('n','b','pop','anchor')]
        controls=tuple(torch.from_numpy(x) for x in (phys,avail,zero))
        calculated={}; hidden={};components={}; ctx=None;ids=None

        def evaluate(label):
            nonlocal ctx,ids
            if label in calculated:return calculated[label]
            if label in ('mean','hold','velocity','last_events','clock'):
                if label=='clock':
                    ts=src['elapsed']
                    if any(type(v) not in (float,int) or not np.isfinite(v) or v<0 for v in ts):
                        raise ValueError('The clock comparison needs a nonnegative elapsed_s at every forecast.')
                    elapsed=np.asarray(ts,dtype=np.float32)
                    pos=(elapsed/np.float32(.2)).astype(int) if d<3 else np.rint(elapsed*100).astype(int)
                    if d>=3 and np.any(pos>=len(s['clock'])):
                        raise ValueError('Birdsong elapsed time exceeds the fitted motif clock.')
                    raw=s['clock'][np.minimum(pos,len(s['clock'])-1)]
                else:
                    raw=np.zeros((length,size),np.float32)
                    if label=='hold':
                        k=19 if d==2 else (18 if d<2 else 8)
                        raw[:,:k]=phys[:,:k]
                        if d==2:raw[:,19:22]=zero[:,19:22]
                    if label=='velocity' and d==2:raw[:,19:22]=phys[:,19:22]
                    if label=='last_events':
                        k=22 if d<2 else 8
                        raw[:,k:]=phys[:,k:]
            else:
                kind,admitted=label.rsplit('_',1)
                if admitted not in MODES or (mode!='combined' and admitted!=mode):
                    raise ValueError('A selected method would require an unavailable input.')
                md=MODES.index(admitted);mode_vector=torch.full((length,),md,dtype=torch.long)
                if kind=='linear':raw=src['anchor'][md]
                elif kind in ('shared','initial_shared','isolated'):
                    net=self.network(kind,d);chunks=[]
                    for start in range(0,length,384):
                        sl=slice(start,start+384)
                        chunks.append(net([(d,n[sl],b[sl],p[sl],mode_vector[sl],a[md,sl])])[0].numpy())
                    raw=np.concatenate(chunks)
                elif kind in ('anchor','trained_anchor'):
                    net=self.network(kind,d)
                    if kind not in components:
                        components[kind]=[]
                        for start in range(0,length,384):
                            sl=slice(start,start+384)
                            chunk=(d,n[sl],b[sl],p[sl],a[:,sl],*(v[sl] for v in controls))
                            components[kind].append(net.candidates([chunk])[0])
                    pieces=[];states=[]
                    for index,part in enumerate(components[kind]):
                        guess,z,_=net.blend(d,mode_vector[index*384:(index+1)*384],part)
                        pieces.append(guess.numpy());states.append(z)
                    hidden[(kind,md)]=torch.cat(states)
                    raw=np.concatenate(pieces)
                elif kind.startswith('replay_'):
                    parent={'replay_shared':'shared','replay_anchor':'anchor','replay_trained':'trained_anchor'}[kind]
                    base=evaluate(parent+'_'+admitted)
                    gains=np.asarray(self.spec['feedback'][kind][d],np.float32)
                    raw=correct(d,admitted,base,src,mean,sd,gains)
                else:
                    base=evaluate('anchor_'+admitted)
                    if ctx is None:ctx,ids=context_blocks(d,src)
                    if kind=='cheap_context':
                        net=self.network(kind,d);state=cheap_states(ctx,md)
                    else:
                        if self.backbone is None:
                            from research import ResearchBackbone
                            if 'research' not in self.spec:
                                raise ValueError('This model edition has no Research checkpoint.')
                            if self.base_folder is None:
                                raise ValueError('Use the Research download and supply the publisher model folder with --base.')
                            for nfile,h in self.spec['research']['files'].items():
                                verified(self.folder,nfile,h)
                            self.backbone=ResearchBackbone(self.folder,self.base_folder,self.spec,self.threads,self.adaptation)
                        net=self.backbone.heads[kind]
                        state=self.backbone.state(kind,ctx,md,depth)
                    step=state[ids]
                    delta=net(step,hidden[('anchor',md)],torch.full_like(mode_vector,d),mode_vector,size)
                    raw=base+(delta*(step.abs().sum(1,keepdim=True)>0)).numpy()
            if not np.isfinite(raw).all():raise ValueError('A forecast contained a nonfinite number.')
            calculated[label]=np.asarray(raw,np.float32)
            return calculated[label]

        output=np.zeros((length,size),np.float32)
        for outcome,(lo,hi) in groups.items():
            output[:,lo:hi]=evaluate(rules[outcome])[:,lo:hi]
        return output,dict(rules),src

    def predict(self,recording,mode='combined',method='shared',passes=None):
        z,rules,inputs=self.values(recording,mode,method,passes)
        d=SOURCES.index(recording['source']);s=self.scales[d]
        v=z*s['y_sd']+s['y_mean']
        windows=[dict(time_s=float(t),trial=int(k),**report_values(d,val))
                 for t,k,val in zip(inputs['time'],inputs['trial'],v,strict=True)]
        out=dict(source=SOURCES[d],inputs=mode,method=method,methods_by_outcome=rules,windows=windows)
        if self.fit_record is not None:
            key='shared' if method=='shared' else 'isolated-'+str(d)
            out['compact_fit']=dict(updates=self.fit_record['updates'],weights_sha256=self.fit_record['files'][key])
        return out


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('recording',nargs='?',type=Path,default=HERE/'examples/HVC.json')
    parser.add_argument('--method',choices=METHODS,default='shared')
    parser.add_argument('--inputs',choices=MODES,default='combined')
    parser.add_argument('--base',type=Path,help='Publisher Research Edition model directory for native methods.')
    parser.add_argument('--adaptation',type=Path,help='Additional weights from train_research.py, for the native method.')
    parser.add_argument('--compact-fit',type=Path,help='A complete train.py output directory for shared or isolated forecasts.')
    parser.add_argument('--passes',type=int,help='Recurrence depth for native methods. The study selected five.')
    parser.add_argument('--threads',type=int,default=4)
    args=parser.parse_args()
    if args.threads<1:parser.error('Use a positive number of threads.')
    torch.set_num_threads(args.threads)
    model=JointMovement(base_folder=args.base,threads=args.threads,adaptation=args.adaptation,compact_fit=args.compact_fit)
    result=model.predict(json.loads(args.recording.read_bytes()),args.inputs,args.method,args.passes)
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':main()

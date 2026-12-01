"""Forecast recorded finger bends and loads from an elapsed 50 ms sensor history."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import torch
from safetensors.torch import load_file

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'training/model'),str(ROOT/'training')]
from data import DOMAINS, MODE_NAMES, USE, baseline, make_features, support, zscore
from network import LoadMotionNet, description
from linear import apply as linear_readout, physical

METHODS=('blend','raw','hold','physical','linear','attention')

def checked(filename, digest):
    path=ROOT/filename
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('The published fingerprint differs for '+filename)
    return path

class GraspForecast:
    def __init__(self, fit_dir=None):
        self.config=json.loads((ROOT/'model.json').read_text())
        self.custom=fit_dir is not None
        if self.custom:
            fit_dir=Path(fit_dir).resolve()
            info=json.loads((fit_dir/'FIT.json').read_text())
            depth=int(info['selected']['weight_depth'])
            weight=fit_dir/f'pass-{depth}.safetensors'
            if sha256(weight.read_bytes()).hexdigest()!=info['weights'][str(depth)]:
                raise ValueError('The fitted weight file differs from its fit record.')
            self.config['autoregressive']=info['autoregressive']
            self.config['passes']=int(info['selected']['passes'])
            self.config['domains']={s:self.config['domains'][s].copy() for s in info['sources']}
            for source,domain in self.config['domains'].items():
                path=fit_dir.parents[1]/('scale-'+source+'.json')
                if sha256(path.read_bytes()).hexdigest()!=info['scale'][source]:
                    raise ValueError('The fitted sensor scale differs from its fit record.')
                domain['scale']=json.loads(path.read_text())
        else:
            weight=checked('weights/grasp.safetensors',self.config['weights'])
        self.net=LoadMotionNet(autoregressive=self.config['autoregressive'])
        self.net.load_state_dict(load_file(str(weight)))
        self.net.eval()

    @torch.inference_mode()
    def predict(self,history,source,mode='paired',method='blend',object_name=None):
        if source not in self.config['domains'] or mode not in MODE_NAMES or not support(source,mode) or method not in METHODS:
            raise ValueError('Choose a listed source, input and method.')
        if self.custom and method!='attention':
            raise ValueError('Use the attention method for a new fit. The released blend was calibrated for the shipped weights.')
        values=np.asarray(history,dtype=np.float32)
        if values.shape!=(9,30) or np.isinf(values).any():
            raise ValueError('Supply nine consecutive bins with 30 fields. Use NaN for missing sensors.')
        domain=self.config['domains'][source]
        native=np.asarray(domain['scale']['present_in_training'],bool)
        if np.isfinite(values[:,~native]).any():
            raise ValueError('The input contains readings in channels unavailable for this source.')
        scale=np.asarray(domain['scale']['scale'][:10],'f4')
        center=np.asarray(domain['scale']['center'][:10],'f4')
        m=MODE_NAMES.index(mode)
        if method=='raw':
            enabled=np.repeat(USE[m,:2],5)
            levels=np.where(enabled & np.isfinite(values[-1,:10]),values[-1,:10],center)
            out=np.broadcast_to(levels,(3,10)).copy()
        else:
            z=zscore(values[None],{source:domain['scale']},source)
            features=make_features(z,m)
            known=object_name is not None
            context=np.asarray([description(source,object_name)] if known else [np.zeros(10)],'f4')
            fixed=baseline(features)
            attention=self.net(torch.from_numpy(features),torch.tensor([DOMAINS[source]]),
                torch.from_numpy(context),self.config['passes'],torch.from_numpy(fixed)).numpy()
            if method=='attention':
                normalized=attention
            else:
                with np.load(checked(domain['linear_file'],domain['linear_hash']),allow_pickle=False) as bank:
                    linear=linear_readout(bank[mode],features,context)
                estimators=np.stack([np.repeat(features[:,-1:,:10],3,axis=1),
                    physical(features,domain['physical']),linear,attention],axis=1)
                if method=='blend':
                    w=np.asarray(domain['blends'][mode]['given' if known else 'hidden'],'f4')
                    pieces=[np.einsum('nkhd,hk->nhd',estimators[:,:,:,i*5:i*5+5],w[:,i,:],optimize=True) for i in (0,1)]
                    normalized=np.concatenate(pieces,axis=2)
                else:
                    normalized=estimators[:,('hold','physical','linear').index(method)]
            out=normalized[0]*scale+center
        out[:,~native[:10]]=np.nan
        return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file',type=Path,default=ROOT/'example.npz')
    parser.add_argument('--source',choices=['brml','reach','handdata'],default='brml')
    parser.add_argument('--mode',choices=MODE_NAMES,default='paired')
    parser.add_argument('--method',choices=METHODS,default=None)
    parser.add_argument('--fit-dir',type=Path,help='Use the selected attention weights and number of passes from this training output.')
    parser.add_argument('--bin',type=int,default=None,help='Zero-based index of the last complete bin to supply.')
    parser.add_argument('--object',default=None,help='Optional known source object or task name. Omit to hide context.')
    args=parser.parse_args()
    torch.set_num_threads(1)
    with np.load(args.file,allow_pickle=False) as data:
        values=data['values'];clock=data['clock_ms']
    if values.ndim!=2 or values.shape[1]!=30 or clock.shape!=(len(values),):
        parser.error('Expected values[N,30] and clock_ms[N].')
    i=len(values)-1 if args.bin is None else args.bin
    if i<8 or i>=len(values):
        parser.error('At least nine earlier or current bins are required.')
    elapsed=clock[i-8:i+1]
    if not np.isfinite(elapsed).all() or not np.all(np.diff(elapsed)==50):
        parser.error('The selected nine bins must have a finite regular clock with 50 ms spacing.')
    method=args.method or ('attention' if args.fit_dir else 'blend')
    try:
        model=GraspForecast(args.fit_dir)
        results=model.predict(values[i-8:i+1],args.source,args.mode,method,args.object)
    except (ValueError, OSError, KeyError) as exc:parser.error(str(exc))
    rows=[[float(n) if np.isfinite(n) else None for n in row] for row in results]
    print(json.dumps({'source':args.source,'mode':args.mode,'method':method,
        'issue_ms':float(clock[i]),'ahead_ms':[100,300,600],
        'units':model.config['domains'][args.source]['units'],'angles_then_loads':rows},indent=2,allow_nan=False))

if __name__=='__main__':
    main()

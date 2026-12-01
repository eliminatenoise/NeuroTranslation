"""Forecast measured microphone energy and multiunit electrode events in the FALCON B1 recording system."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
import torch
from torch import nn
from safetensors.torch import load_file
from temporal_block import Block

HERE=Path(__file__).resolve().parent
MODES=('neural','sound','both')
METHODS=('selected','scratch','transfer','linear','last','clock','mean')
EDGES=(250,500,1000,1500,2200,3200,4800,7000,10000)
SEEDS=(241,487,769)

class VocalForecaster(nn.Module):
    def __init__(self):
        super().__init__()
        self.neural=nn.Linear(85,48,bias=False);self.sound=nn.Linear(8,48,bias=False);self.mode=nn.Embedding(3,48)
        self.times=nn.Parameter(torch.randn(8,48)*.025);self.blocks=nn.ModuleList([Block(48),Block(48)])
        self.norm=nn.LayerNorm(48);self.output=nn.Linear(48,93);nn.init.zeros_(self.output.weight);nn.init.zeros_(self.output.bias)
    def forward(self,n,s,m,anchor):
        x=self.neural(n)*(m!=1)[:,None,None]+self.sound(s)*(m!=0)[:,None,None]+self.mode(m)[:,None]+self.times
        for layer in self.blocks:x=layer(x)
        return anchor+self.output(self.norm(x[:,-1]))

def digest(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()

def band_energy(pcm):
    x=np.asarray(pcm,dtype=float)
    if x.shape!=(8000,) or not np.isfinite(x).all():raise ValueError('Supply exactly 8,000 finite microphone samples at 25 kHz.')
    windows=x.reshape(8,1000)[:,-500:];taper=np.hanning(500);freq=np.fft.rfftfreq(500,1/25000)
    sp=np.fft.rfft((windows-windows.mean(1,keepdims=True))*taper,axis=-1)
    power=(sp.real**2+sp.imag**2)*(2/(500*np.sum(taper**2)))
    return np.log1p(np.stack([power[:,(freq>=a)&(freq<b)].sum(1) for a,b in zip(EDGES[:-1],EDGES[1:])],axis=-1)).astype(np.float32)

def supplied(record,mode):
    if record.get('format')!=1 or record.get('history_end_ms')!=list(range(-280,1,40)):
        raise ValueError('Use format 1 and eight 40 ms bins ending at −280, −240, …, 0 ms.')
    counts=np.zeros((8,85),np.float32);audio=np.zeros((8,8),np.float32)
    if mode in ('neural','both'):
        counts=np.asarray(record.get('event_counts'),dtype=float)
        if counts.shape!=(8,85) or not np.isfinite(counts).all() or np.any(counts<0) or not np.array_equal(counts,np.rint(counts)):
            raise ValueError('Neural input requires an 8 by 85 array of nonnegative integer event counts.')
        counts=counts.astype(np.float32)
    if mode in ('sound','both'):
        if 'band_energy' in record and 'microphone_samples' in record:
            raise ValueError('Supply either band_energy or microphone_samples, not both.')
        if 'band_energy' in record:
            audio=np.asarray(record['band_energy'],np.float32)
        else:
            if record.get('sample_rate_hz')!=25000:raise ValueError('The raw microphone input requires a 25 kHz sample rate.')
            audio=band_energy(record.get('microphone_samples'))
        if audio.shape!=(8,8) or not np.isfinite(audio).all() or np.any(audio<0):
            raise ValueError('Supply eight nonnegative log-band energies for each of eight history bins.')
    return counts,audio

class Forecast:
    def __init__(self,folder=HERE):
        self.folder=Path(folder);self.spec=json.loads((self.folder/'MODEL.json').read_bytes())
        for f,proof in self.spec['runtime'].items():
            if digest(self.folder/f)!=proof:raise ValueError('Model file differs from its published fingerprint: '+f)
        self.scales=dict(np.load(self.folder/'linear.npz',allow_pickle=False))
        self.clock=np.load(self.folder/'clock.npz',allow_pickle=False)['clock'];self.networks={}

    def networks_for(self,kind):
        if kind not in self.networks:
            self.networks[kind]=[]
            for seed in SEEDS:
                model=VocalForecaster();model.load_state_dict(load_file(str(self.folder/'weights'/f'{kind}-{seed}.safetensors')))
                self.networks[kind].append(model.eval())
        return self.networks[kind]

    @torch.inference_mode()
    def predict(self,record,mode='both',method='selected'):
        if mode not in MODES or method not in METHODS:raise ValueError('Unknown input mode or forecast method.')
        counts,audio=supplied(record,'reference' if method in ('mean','clock') else mode);s=self.scales;ym,ys=s['y_mean'],s['y_sd']
        n=np.clip((counts*25-s['neural_mean'])/s['neural_sd'],-8,8).astype(np.float32)
        b=np.clip((audio-s['sound_mean'])/s['sound_sd'],-8,8).astype(np.float32)
        x=np.r_[n.reshape(4,2,85).mean(1).ravel(),b.reshape(4,2,8).mean(1).ravel()]
        if method=='selected':rules=self.spec['selected'][mode]
        elif method in ('scratch','transfer','linear'):rules={k:method+'_'+mode for k in ('energy','counts_standardized')}
        else:rules={k:method for k in ('energy','counts_standardized')}
        calculated={}
        for used in set(rules.values()):
            if used=='mean':pred=ym.copy()
            elif used=='last':pred=np.r_[audio[-1],counts[-1]]
            elif used=='clock':
                elapsed=record.get('elapsed_ms')
                if type(elapsed) not in (int,float) or not np.isfinite(elapsed) or not 0<=elapsed<=900:
                    raise ValueError('The clock reference requires elapsed_ms between 0 and 900 from a known motif start.')
                pred=self.clock[int(np.rint(elapsed/10))]*ys+ym
            else:
                kind,allowed=used.split('_');m=MODES.index(allowed);anchor=x@s['weights'][m]+s['offset'][m]
                if kind=='linear':z=anchor
                else:
                    ts=(torch.from_numpy(n[None]),torch.from_numpy(b[None]),torch.tensor([m]),torch.from_numpy(anchor[None]))
                    z=np.mean([model(*ts)[0].numpy() for model in self.networks_for(kind)],axis=0)
                pred=z*ys+ym
            if not np.isfinite(pred).all():raise ValueError('A forecast was nonfinite.')
            calculated[used]=pred
        bands=calculated[rules['energy']][:8];events=np.maximum(calculated[rules['counts_standardized']][8:],0)
        return dict(source='FALCON B1',input_mode=mode,method=method,used=rules,energy_window_ms=[20,40],event_window_ms=[0,40],
                band_edges_hz=list(EDGES),band_energy=None if method=='last' and mode=='neural' else bands.tolist(),
                expected_events=None if method=='last' and mode=='sound' else events.tolist())

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('recording',type=Path,nargs='?',default=HERE/'example.json')
    p.add_argument('--inputs',choices=MODES,default='both');p.add_argument('--method',choices=METHODS,default='selected')
    a=p.parse_args();torch.set_num_threads(2)
    print(json.dumps(Forecast().predict(json.loads(a.recording.read_bytes()),a.inputs,a.method),indent=2,allow_nan=False))
if __name__=='__main__':main()

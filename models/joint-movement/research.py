"""Restore the publisher's original recurrent backbone and the selected movement weights."""
from pathlib import Path
import sys

import torch
import json
from hashlib import file_digest
from safetensors.torch import load_file

from native_arch import NativeObservation, NativeCorrection


class ResearchBackbone:
    def __init__(self, folder, base_folder, manifest, threads, adaptation=None):
        if base_folder is None:
            raise ValueError('This forecast needs the Research download and the publisher model folder supplied with --base.')
        spec=manifest['research']
        publisher=folder/'published'
        sys.path.insert(0,str(publisher))
        import demo
        if Path(demo.__file__).resolve()!=(publisher/'demo.py').resolve():
            raise ValueError('An unrelated base loader is already imported.')
        baseline,_=demo.self_test()
        if baseline['weights'][demo.MODEL_STATE]['sha256']!=spec['starting_readout']:
            raise ValueError('The starting Research Edition readout has a different fingerprint.')
        self.base=demo.load_preview(Path(base_folder),baseline,threads).eval().requires_grad_(False)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(spec['seed'])
            self.bridge=NativeObservation().eval()
        prior=load_file(str(folder/'grasp-recurrence.safetensors'))
        self.named={'query':self.base.query}
        for name,mod in [('native',self.base.backbone.native),('sensor_messages',self.base.backbone.sensor_messages),
                         ('time',self.base.time_projection),('observation',self.bridge)]:
            self.named.update((name+'.'+n,p) for n,p in mod.named_parameters())
        with torch.no_grad():
            for k,v in prior.items():
                name='observation.legacy.weight' if k=='ingress.projection.weight' else k
                self._copy(name,v)
        self.folder,self.spec=folder,spec
        self.custom=None
        self.heads={}
        for method,r in spec['methods'].items():
            head=NativeCorrection(2304).eval()
            head.load_state_dict(load_file(str(folder/r['head'])))
            self.heads[method]=head
        changed=load_file(str(folder/spec['methods']['native']['state']))
        self.original={n:self.named[n].detach().clone() for n in changed}
        self.active='initial'
        if adaptation is not None:
            directory=Path(adaptation)
            info=json.loads((directory/'ADAPTATION.json').read_bytes())
            with (folder/'MODEL.json').open('rb') as f:
                if info['starting_model']!=file_digest(f,'sha256').hexdigest():
                    raise ValueError('The additional fit belongs to a different released model.')
            for name in ('native.safetensors','head.safetensors'):
                with (directory/name).open('rb') as f:
                    if file_digest(f,'sha256').hexdigest()!=info['files'][name]:
                        raise ValueError('Additional fit fingerprint mismatch for '+name)
            self.custom=directory
            self.heads['native'].load_state_dict(load_file(str(directory/'head.safetensors')))

    def _copy(self,name,value):
        p=self.named[name]
        if p.dtype!=value.dtype or p.shape!=value.shape:
            raise ValueError('Incompatible Research Edition parameter '+name)
        p.copy_(value)

    @torch.no_grad()
    def state(self,method,ctx,mode,depth):
        state='custom' if self.custom is not None and method=='native' else self.spec['methods'][method].get('state','initial')
        if state!=self.active:
            if state=='initial':arrays=self.original
            elif state=='custom':arrays=load_file(str(self.custom/'native.safetensors'))
            else:arrays=load_file(str(self.folder/state))
            if set(arrays)!=set(self.original):
                raise ValueError('The Research checkpoint parameter names differ.')
            for name,v in arrays.items():
                self._copy(name,v)
            self.active=state
        output=torch.zeros((len(ctx['domain']),2304))
        md=torch.tensor([mode])
        for i in range(len(output)):
            if ((ctx['n_seen'][i]&(mode!=1))|(ctx['b_seen'][i]&(mode!=0))).any():
                output[i]=self.bridge(self.base,ctx,torch.tensor([i]),md,depth)[0]
        return output

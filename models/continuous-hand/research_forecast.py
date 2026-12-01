"""Run one complete physical history at a time through the adapted Research Edition."""
import argparse,importlib.util,json,sys
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
HERE=Path(__file__).resolve().parent
entry=importlib.util.spec_from_file_location('continuous_hand_inputs',HERE/'forecast.py')
inputs=importlib.util.module_from_spec(entry);entry.loader.exec_module(inputs)
GROUPS=('motion-middle','motion-all','force-body','force-all')

class ResearchSession:
    def __init__(self,joint,grip,base,update,variant):
        self.variant=variant;self.spec=inputs.read(HERE/'research.json')
        cfg=self.spec;self.compact,self.compact_passes=inputs.restore_compact(HERE/'weights/native-input.safetensors',cfg['input_network'])
        with np.load(inputs.checked(HERE/'research-heads.npz',cfg['heads']),allow_pickle=False) as h:self.heads=dict(h)
        if variant=='local':
            torch.set_num_threads(4)
            return
        if not all([joint,grip,base,update]):raise ValueError('The native variants require --joint, --grip, --base and --update.')
        settings=inputs.read(inputs.checked(joint/'MODEL.json',cfg['joint_manifest']))
        for name,fingerprint in settings['research']['files'].items():inputs.checked(joint/name,fingerprint)
        sys.path.insert(0,str(joint.resolve()))
        from research import ResearchBackbone
        net=ResearchBackbone(joint,base,settings,threads=4)
        g=load_file(str(inputs.checked(grip/'updated-state.safetensors',cfg['starting_grip'])))
        previous=variant in ('initial','fixed')
        selected=update/('movement-selected.safetensors' if previous else 'continuous-hand.safetensors')
        hand=load_file(str(inputs.checked(selected,cfg['previous_hand'] if previous else cfg['selected_update'])))
        if set(hand)-{'finger_input'}!=set(g)-{'grip_input'}:raise ValueError('Incompatible hand update parameter names.')
        with torch.no_grad():
            for k,v in load_file(str(joint/settings['research']['methods']['native']['state'])).items():net._copy(k,v)
            g.pop('grip_input')
            for k,v in g.items():net._copy(k,v)
            self.mapping=hand.pop('finger_input')
            for k,v in hand.items():net._copy(k,v)
        self.native=net
    @torch.inference_mode()
    def forecast(self,stream,idx,mode):
        group=stream.kind+'-'+mode
        if group not in GROUPS:raise ValueError('Native heads cover '+', '.join(GROUPS)+'.')
        if idx<9 or idx>=len(stream.data) or (idx-9)%5:raise ValueError('Use a scheduled bin: 9, 14, 19, and every fifth bin thereafter.')
        inputs.require_mode(stream,mode)
        ix=np.asarray([idx]);x=torch.from_numpy(stream.features(ix,mode));task=torch.tensor([int(stream.kind=='force')])
        prior=torch.from_numpy(inputs.anchor(stream,ix,mode));tokens=self.compact.tokens(x,task)
        pred=self.compact(x,task,self.compact_passes,prior).numpy()[0];h=self.heads
        local=(tokens[0,-1].numpy().astype('f8')-h['lm'])@h['lp'];features=[np.ones(1),local]
        if self.variant!='local':
            net=self.native;b=net.base;e=net.bridge.output(torch.tanh(tokens@self.mapping))
            ages=torch.log1p(torch.arange(7,-1,-1).float()*.05/.02)
            q=b.query;seq=torch.cat((e+b.time_projection(ages[:,None])[None],q),1)
            context=torch.cat((e,torch.zeros_like(q)),1);mask=torch.ones(seq.shape[:2],dtype=torch.bool);mask[:,-1]=False
            raw=b.backbone(seq,context,mask,passes=self.spec['passes']).last_hidden_state[:,-1].float()
            z=torch.nn.functional.layer_norm(raw,(2304,))[0].numpy()
            features.append((z-h['mu'])@h['proj'])
        design=np.concatenate(features);out=(pred+12*(design@h[self.variant][GROUPS.index(group)]).reshape(3,18)).astype('f4')
        return out[:,inputs.OUTS[stream.kind]]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['joint','grip','base','update','input','output']:p.add_argument('--'+name,type=Path)
    p.add_argument('--variant',choices=('updated','fixed','initial','local'),default='updated')
    p.add_argument('--task',choices=('motion','force'),default='motion');p.add_argument('--mode',choices=('all','middle','body'),default='all')
    p.add_argument('--bin',type=int,help='Forecast using observations up to this bin.')
    a=p.parse_args();stream=inputs.open_stream(a.input or HERE/('example-'+a.task+'.npz'),a.task,a.bin);ix=int(stream.issues()[-1])
    if a.bin is not None and ix!=a.bin:p.error('Choose bin 9, 14 or any subsequent fifth bin.')
    result=ResearchSession(a.joint,a.grip,a.base,a.update,a.variant).forecast(stream,ix,a.mode)
    if a.output:np.savez_compressed(a.output,change=result,bin=ix,lead_ms=[100,300,600])
    else:print(json.dumps({'bin':ix,'lead_ms':[100,300,600],'unit':'degrees' if a.task=='motion' else 'calibration percentage points','change':result.tolist()},allow_nan=False))
if __name__=='__main__':main()

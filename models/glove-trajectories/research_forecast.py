"""Run the five-pass full Research Edition on the same past-only inputs as forecast.py."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import load_file
import importlib.util
HERE=Path(__file__).resolve().parent
entry=importlib.util.spec_from_file_location('hand_glove_inputs',HERE/'forecast.py')
hand_inputs=importlib.util.module_from_spec(entry)
entry.loader.exec_module(hand_inputs)
load_packet=hand_inputs.load_packet
from compact import TrajectoryNet, tensors, AVAILABLE, MODES


def fingerprint(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()


def require(path,digest):
    if fingerprint(path)!=digest:raise ValueError('File fingerprint differs: '+str(path))


def run(args):
    source=json.loads((HERE/'research.json').read_text())
    require(args.joint/'MODEL.json',source['joint_manifest'])
    require(args.grip/'updated-state.safetensors',source['initial_grip'])
    require(HERE/'research-heads.npz',source['heads'])
    require(HERE/'weights/all/attention.safetensors',source['compact'])
    sys.path.insert(0,str(args.joint.resolve()))
    from research import ResearchBackbone
    joint=json.loads((args.joint/'MODEL.json').read_text())
    for n,h in joint['research']['files'].items():require(args.joint/n,h)
    net=ResearchBackbone(args.joint,args.base,joint,threads=4)
    with torch.no_grad():
        for name,val in load_file(str(args.joint/joint['research']['methods']['native']['state'])).items():net._copy(name,val)
        state=load_file(str(args.grip/'updated-state.safetensors'))
        mapping=state.pop('grip_input')
        for name,val in state.items():net._copy(name,val)
        if args.variant=='updated':
            if args.update is None:raise ValueError('Supply --update from the optional Research download.')
            update=args.update/'movement-selected.safetensors';require(update,source['selected_update'])
            state=load_file(str(update));mapping=state.pop('finger_input')
            for name,val in state.items():net._copy(name,val)
    weights=load_file(str(HERE/'weights/all/attention.safetensors'));compact=TrajectoryNet();compact.load_state_dict(weights)
    compact.eval().requires_grad_(False);data=load_packet(args.input or HERE/'invented-example.npz')
    has_pose=np.isfinite(data['pose']).any(axis=(1,2));has_emg=np.isfinite(data['emg']).any(axis=(1,2))
    if not has_pose.all() or (args.mode=='CPE' and not has_emg.all()):raise ValueError('The requested sensors are missing from at least one row.')
    x,c,p=tensors(data,list(range(40)));flags=torch.from_numpy(AVAILABLE[MODES.index(args.mode)])[None]
    with np.load(HERE/'weights/all/template.npz',allow_pickle=False) as t:base_template=torch.from_numpy(t['values'])
    b=net.base; outputs=[]
    with np.load(HERE/'research-heads.npz',allow_pickle=False) as heads, torch.no_grad():
        for batch in torch.arange(len(c)).split(1):
            flag=flags.expand(len(batch),-1)
            tok=compact.tokens(x[batch],c[batch],p[batch],flag)
            pred=(base_template[c[batch],p[batch]]+compact(x[batch],c[batch],p[batch],flag,source['compact_passes'])).numpy()
            local=(tok[:,-1].numpy().astype('f8')-heads['lm'])@heads['lp']
            design=np.column_stack((np.ones(len(batch)),local))
            if args.variant!='local':
                evidence=net.bridge.output(torch.tanh(tok @ mapping));ages=torch.log1p(torch.arange(7,-1,-1).float()*.05/.02)
                query=b.query.expand(len(batch),-1,-1)
                frames=torch.cat((evidence+b.time_projection(ages[:,None])[None],query),1)
                context=torch.cat((evidence,torch.zeros_like(query)),1)
                mask=torch.ones(frames.shape[:2],dtype=torch.bool);mask[:,-1]=False
                raw=b.backbone(frames,context,mask,passes=5).last_hidden_state[:,-1].float()
                z=F.layer_norm(raw,(2304,)).numpy()
                design=np.column_stack((design,(z-heads['hm'])@heads['hp']))
            h=heads[args.variant][0 if args.mode=='CPE' else 1]
            outputs.append(pred+(design@h).reshape(-1,3,12)*12)
    out=np.concatenate(outputs)
    if args.output:np.savez_compressed(args.output,key=data['key'],changes_deg=out,leads_ms=[100,300,600])
    else:print(json.dumps({'unit':'degree change','mode':args.mode,'variant':args.variant,'forecasts':out.tolist()},allow_nan=False))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--joint',type=Path,required=True);p.add_argument('--grip',type=Path,required=True);p.add_argument('--base',type=Path,required=True)
    p.add_argument('--update',type=Path);p.add_argument('--input',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--mode',choices=('CPE','CP'),default='CPE');p.add_argument('--variant',choices=('updated','fixed','initial','local'),default='updated')
    run(p.parse_args())
if __name__=='__main__':main()

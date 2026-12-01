"""Forecast changes in twelve finger joints from a supported movement or a past sensor packet."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
import torch
from safetensors.torch import load_file

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'training/model'),str(HERE/'training')]
from data import CUES,JOINTS,PHASES,MODES,muscle_features,velocity
from compact import tensors,forecast,TrajectoryNet
from statistical import predict

def call(packet,mode,scope='all',refit=None):
    spec=json.loads((HERE/'MODEL.json').read_text())
    p=HERE/'weights'/scope
    fit_record=None
    if refit is not None:
        refit=Path(refit)
        fit_record=json.loads((refit/('chosen-'+scope+'.json')).read_text())
        p=refit/'linear'/scope
    with np.load(p/'template.npz',allow_pickle=False) as z:table=z['values']
    if mode=='words':
        with np.load(HERE/'weights/word-rules.npz',allow_pickle=False) as z:
            return z['language'][packet['key'][:,4],packet['key'][:,5]]
    if mode=='hold':return np.zeros((len(packet['key']),3,12),dtype=np.float32)
    if mode=='velocity':return velocity(packet)*np.array(spec['damping'] if fit_record is None else fit_record['damping'])[None,:,None]
    choice=spec['variants'][scope] if fit_record is None else fit_record
    known=choice['known']
    model=TrajectoryNet()
    weight_path=p/'attention.safetensors' if fit_record is None else refit/fit_record['attention_file']
    if fit_record is not None:
        from protocol import sha
        if sha(weight_path)!=fit_record['attention_sha256'] or sha(p/'template.npz')!=fit_record['template_sha256']:
            raise ValueError('The selected refit weights or template changed on disk')
    model.load_state_dict(load_file(str(weight_path)));model.eval()
    y=forecast(model,tensors(packet,known),torch.from_numpy(table),mode,choice['depth'])
    if scope=='unseen':return y
    weights=(spec['blend'] if fit_record is None else fit_record['blend'])[mode]
    value=weights[1]*y
    if weights[0]:
        with np.load(p/(mode+'.npz'),allow_pickle=False) as bank:
            value+=weights[0]*predict(packet,mode,table,bank,known)
    cue=packet['key'][:,4] if 'C' in mode else np.full(len(y),40)
    value+=weights[2]*table[cue,packet['key'][:,5]]
    return value

def load_packet(path):
    with np.load(path,allow_pickle=False) as source:
        key=np.asarray(source['key']); pose=np.asarray(source['pose'],dtype='f4');step=np.asarray(source['step'],dtype='f4')
        emg=np.asarray(source['emg'],dtype='f4')
    n=len(key)
    if key.ndim!=2 or key.shape[1]!=9 or key.dtype.kind not in 'iu' or not n:
        raise ValueError('key must contain nine integers for every forecast row')
    if np.any((key[:,4]<0)|(key[:,4]>39)|(key[:,5]<0)|(key[:,5]>6)):
        raise ValueError('Movement or cue-phase index outside the study roster')
    if pose.shape!=(n,8,12) or step.shape!=pose.shape or emg.shape!=(n,8,16):
        raise ValueError('Each row needs eight time bins with twelve joint angles and sixteen padded muscle channels')
    for v in (pose,step,emg):
        if np.isinf(v).any():raise ValueError('Use NaN for unavailable channels')
    return dict(key=key,pose=pose,step=step,emg=emg,energy=muscle_features(emg))

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--input',type=Path);a.add_argument('--output',type=Path)
    a.add_argument('--mode',choices=[*MODES,'hold','velocity','words'],default='CPE')
    a.add_argument('--refit',type=Path,help='Use weights and selection saved in this training/model directory by train.py fit.')
    a.add_argument('--scope',choices=('all','unseen'),default='all')
    a.add_argument('--cue',help='One English description from --list; use with --mode words')
    a.add_argument('--phase',type=int,default=1,choices=range(7));a.add_argument('--list',action='store_true');x=a.parse_args()
    if x.list:print(json.dumps({'descriptions':CUES,'phases':PHASES,'joints':JOINTS},indent=2));return
    if x.cue:
        if x.mode!='words' or x.input:a.error('--cue needs --mode words, without --input')
        match=[i for i,n in enumerate(CUES) if n.casefold()==x.cue.strip().casefold()]
        if not match:a.error('Choose a recorded instruction from --list.')
        key=np.zeros((1,9),dtype='i4');key[0,[4,5]]=[match[0],x.phase];data={'key':key}
    else:
        data=load_packet(x.input or HERE/'invented-example.npz')
        if x.mode in MODES:
            if 'P' in x.mode and not np.isfinite(data['pose']).any(axis=(1,2)).all():a.error('The selected mode needs observed angles for every example.')
            if 'E' in x.mode and not np.isfinite(data['emg']).any(axis=(1,2)).all():a.error('The selected mode needs observed muscle channels for every example.')
    torch.set_num_threads(3);torch.set_num_interop_threads(1)
    if x.refit and x.mode=='words':a.error('The compact refit covers sensor forecasts. Word forecasts use the separate stored language study.')
    y=call(data,x.mode,x.scope,x.refit)
    if x.output:np.savez_compressed(x.output,key=data['key'],changes_deg=y,leads_ms=np.array([100,300,600]))
    else:print(json.dumps({'input':str(x.input) if x.input else (x.cue or 'Invented example'),'unit':'degree change',
                           'lead_ms':[100,300,600],'joints':JOINTS,'prediction':y.tolist()},indent=2,allow_nan=False))
if __name__=='__main__':main()

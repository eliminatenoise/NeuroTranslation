"""Predict a 120 ms movement from five measured or estimated three-dimensional poses."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
from pose_features import features,INDEX
from spatial_model import SpatialMotion,muscle_features
from stereo import Camera,reconstruct

ROOT=Path(__file__).resolve().parent
def calibrated(views):
    if len(views)!=2 or any(len(v['frames'])!=5 for v in views):raise ValueError('Two synchronized five-frame views are required')
    cs=[]
    for view in views:
        c=view['calibration']
        cs.append(Camera(c['intrinsic'],c['radial'],c['rotation'],c['translation_mm'],c.get('pixel_scale',1),c.get('pixel_origin',0)))
    rows=[]
    for a,b in zip(views[0]['frames'],views[1]['frames'],strict=True):
        if not np.isfinite([a['t'],b['t']]).all() or abs(a['t']-b['t'])>1e-6:raise ValueError('Camera timestamps must match')
        def sites(q):
            seq=q['xy'];seq=[seq[int(i)] for i in INDEX] if len(seq)==33 else seq
            if len(seq)!=12:raise ValueError('Supply twelve sites or all 33 detector landmarks')
            result=np.full((12,2),np.nan)
            for j,val in enumerate(seq):
                if val is not None:
                    p=np.asarray(val,float)
                    if p.shape!=(2,) or not np.isfinite(p).all():raise ValueError('Invalid pixel coordinates')
                    result[j]=p
            return result
        xyz,valid,_=reconstruct(sites(a),sites(b),*cs)
        rows.append(dict(t=a['t'],xyz=[x.tolist() if ok else None for x,ok in zip(xyz,valid,strict=True)]))
    return rows

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--model',type=Path,default=ROOT)
    p.add_argument('--threads',type=int,default=4);args=p.parse_args()
    if args.threads<1:p.error('Threads must be positive')
    record=json.loads(args.input.read_bytes());meta=json.loads((args.model/'model.json').read_bytes())
    if record.get('unit')!='mm' or ('frames' in record)==('views' in record):p.error('Provide one frame sequence or a calibrated pair, with unit mm')
    if record.get('method','model')!='model':p.error('This Python entry runs the trained model. The JavaScript entry also offers image tracking feedback and the physical comparisons.')
    rows=calibrated(record['views']) if 'views' in record else record['frames']
    if len(rows)!=5:p.error('Five chronological poses are required')
    x=np.full((5,12,3),np.nan);signal=np.full((5,8),np.nan);ts=np.array([r['t'] for r in rows],float)
    if not np.isfinite(ts).all() or (np.diff(ts)<=0).any() or (np.diff(ts)>.240000001).any():p.error('Times must increase with gaps at most 240 ms')
    for i,r in enumerate(rows):
        if len(r['xyz'])!=12:p.error('Each pose needs twelve body sites')
        for j,pt in enumerate(r['xyz']):
            if pt is not None:
                a=np.asarray(pt,float)
                if a.shape!=(3,) or not np.isfinite(a).all():p.error('Coordinates must be finite triples or null')
                x[i,j]=a
        if r.get('rms_volts') is not None:
            if len(r['rms_volts'])!=8:p.error('Eight optional muscle readings are required')
            for j,value in enumerate(r['rms_volts']):
                if value is not None:
                    if not np.isfinite(value) or value<0:p.error('Invalid RMS voltage')
                    signal[i,j]=value
    ref=record.get('reference','lab')
    if ref not in ('lab','hips'):p.error('Choose lab or hips as the reference')
    if ref=='hips':x=x-x[:,6:8].mean(1,keepdims=True)
    j=np.arange(12);ft,v,r,o,ok=features(np.repeat(x[None],12,0),np.broadcast_to(ts-ts[-1],(12,5)),j)
    path=args.model/'spatial-motion.safetensors'
    with path.open('rb') as f:
        if file_digest(f,'sha256').hexdigest()!=meta['checkpoint_sha256']:raise ValueError('Checkpoint differs from model.json')
    torch.set_num_threads(args.threads);model=SpatialMotion(np.zeros((6,20))).eval();model.load_state_dict(load_file(str(path)))
    m=muscle_features(np.repeat(signal[None],12,0),meta['muscle_rms_volts_median'],j)
    with torch.no_grad():delta=model(torch.from_numpy(ft),torch.from_numpy(v),torch.as_tensor(j),torch.from_numpy(m) if record.get('use_muscles') is True else None).numpy()
    preds=np.where(ok[:,None],o+r[:,None]*delta,o)
    out=[dict(position=a.tolist() if np.isfinite(a).all() else None,support='forecast' if good else 'hold' if np.isfinite(a).all() else 'missing') for a,good in zip(preds,ok)]
    print(json.dumps(dict(checkpoint=meta['checkpoint_sha256'],horizon_ms=120,reference=ref,joints=out),allow_nan=False))
if __name__=='__main__':main()

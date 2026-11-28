"""Fine-tune the released spatial checkpoint on new, explicitly separated motion recordings."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
from safetensors.torch import load_file,save_file
import torch
from pose_features import features
from spatial_model import SpatialMotion,muscle_features

ROOT=Path(__file__).resolve().parent

def examples(path,median):
    tensors=[];groups=set()
    with path.open() as f:
        for line_no,line in enumerate(f,1):
            if not line.strip():continue
            record=json.loads(line)
            if record.get('unit')!='mm':raise ValueError(f'Row {line_no} needs unit mm')
            group=record['group'];joint=record['point_index'];rows=record['frames']
            if not isinstance(group,str) or not group or type(joint) is not int or joint not in range(12) or len(rows)!=5:
                raise ValueError(f'Invalid group, point index or history length in row {line_no}')
            ts=np.array([r['t'] for r in rows],float);gaps=np.diff(ts)
            if not np.isfinite(ts).all() or (gaps<=0).any() or (gaps>.240000001).any():raise ValueError(f'Invalid times in row {line_no}')
            x=np.full((1,5,12,3),np.nan);m=np.full((1,5,8),np.nan)
            for i,r in enumerate(rows):
                if len(r['xyz'])!=12:raise ValueError(f'Expected twelve body points in row {line_no}')
                for j,v in enumerate(r['xyz']):
                    if v is not None:
                        a=np.asarray(v,float)
                        if a.shape!=(3,) or not np.isfinite(a).all():raise ValueError(f'Invalid coordinates in row {line_no}')
                        x[0,i,j]=a
                signal=r.get('rms_volts')
                if signal is not None:
                    if len(signal)!=8:raise ValueError(f'Expected eight muscle readings in row {line_no}')
                    for j,v in enumerate(signal):
                        if v is not None:
                            if not np.isfinite(v) or v<0:raise ValueError(f'Invalid RMS voltage in row {line_no}')
                            m[0,i,j]=v
            target=np.asarray(record['target_xyz_mm'],float)
            if target.shape!=(3,) or not np.isfinite(target).all():raise ValueError(f'Invalid target in row {line_no}')
            ft,v,r,o,ok=features(x,(ts-ts[-1])[None],np.array([joint]))
            if not ok[0]:raise ValueError(f'Insufficient pose support in row {line_no}')
            mf=muscle_features(m,median,np.array([joint]))
            tensors.append((ft[0],v[0],joint,mf[0],((target-o[0])/r[0]).astype(np.float32)));groups.add(group)
    if not tensors:raise ValueError('Expected at least one usable training or validation row')
    return [torch.as_tensor(np.asarray(x)) for x in zip(*tensors)],groups

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--train',type=Path,required=True);arg.add_argument('--validation',type=Path,required=True)
    arg.add_argument('--output',type=Path,required=True);arg.add_argument('--epochs',type=int,default=25)
    arg.add_argument('--threads',type=int,default=4);arg.add_argument('--seed',type=int,default=19)
    args=arg.parse_args()
    if min(args.epochs,args.threads)<1:arg.error('Choose positive thread and epoch counts.')
    if args.output.exists():arg.error('Choose a new output folder to preserve existing weights.')
    torch.set_num_threads(args.threads);torch.manual_seed(args.seed);torch.set_float32_matmul_precision('highest')
    meta=json.loads((ROOT/'model.json').read_bytes())
    x,training=examples(args.train,meta['muscle_rms_volts_median']);y,validation=examples(args.validation,meta['muscle_rms_volts_median'])
    if training&validation:arg.error('A participant or source group occurs in both files.')
    model=SpatialMotion(np.zeros((6,20)));base=ROOT/'spatial-motion.safetensors'
    with base.open('rb') as f:
        if file_digest(f,'sha256').hexdigest()!=meta['checkpoint_sha256']:raise ValueError('The starting weights differ from the released checkpoint.')
    model.load_state_dict(load_file(str(base)));optimizer=torch.optim.AdamW(model.parameters(),lr=.00045,weight_decay=.001,foreach=False)
    args.output.mkdir(parents=True);dest=args.output/'spatial-motion.safetensors';history=[]
    def validate():
        model.eval();total=0.
        with torch.no_grad():
            for i in range(0,len(y[2]),256):
                a=slice(i,i+256);pred=model(y[0][a],y[1][a],y[2][a],y[3][a])
                total+=torch.linalg.vector_norm(pred-y[4][a],dim=-1).sum().item()
        return total/len(y[2])
    best=validate();best_epoch=0;save_file(model.state_dict(),str(dest));history.append(best)
    for epoch in range(1,args.epochs+1):
        model.train()
        for ids in torch.randperm(len(x[2])).split(128):
            optimizer.zero_grad(set_to_none=True);mask=torch.rand(len(ids),1,1)>=.5
            pred=model(x[0][ids],x[1][ids],x[2][ids],x[3][ids]*mask)
            loss=((pred-x[4][ids]).square().sum(-1)+.000025).sqrt().mean();loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);optimizer.step()
        score=validate();history.append(score)
        if score<best:
            best=score;best_epoch=epoch;staged=dest.with_suffix('.tmp');save_file(model.state_dict(),str(staged));staged.replace(dest)
    with dest.open('rb') as f:meta['checkpoint_sha256']=file_digest(f,'sha256').hexdigest()
    (args.output/'model.json').write_text(json.dumps(meta,indent=2)+'\n')
    (args.output/'fit.json').write_text(json.dumps(dict(selected_epoch=best_epoch,normalized_validation_endpoint_error=history,
        fitting_groups=len(training),validation_groups=len(validation),seed=args.seed,precision='FP32',starting_checkpoint=base.name),indent=2)+'\n')
if __name__=='__main__':main()

"""Run a batch of compatible measurement histories through the shared model using ONNX Runtime."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
import onnxruntime as ort
from recording import SOURCES, MODES, load_recording, report_values

HERE=Path(__file__).resolve().parent


def pad(x,width):
    return np.pad(x,[(0,0)]*(x.ndim-1)+[(0,width-x.shape[-1])])


def prepared(d,mode,n,b,p,anchor):
    size=len(n)
    return dict(electrical=pad(n,128),body=pad(b,44),population=pad(p,12),anchor=pad(anchor,93),
                source=np.full(size,d,np.int64),mode=np.full(size,mode,np.int64))


def session(path,threads):
    if type(threads) is not int or threads<1:raise ValueError('Use a positive number of threads.')
    options=ort.SessionOptions();options.intra_op_num_threads=threads;options.inter_op_num_threads=1
    options.add_session_config_entry('session.intra_op.allow_spinning','0')
    return ort.InferenceSession(str(path),sess_options=options,providers=['CPUExecutionProvider'])


def predict(records,mode='combined',folder=HERE,threads=2):
    folder=Path(folder)
    graph=folder/'joint-movement.onnx'
    spec=json.loads((folder/'ONNX.json').read_bytes())
    with graph.open('rb') as f:
        if file_digest(f,'sha256').hexdigest()!=spec['graph_sha256']:raise ValueError('Unexpected model graph fingerprint.')
    run=session(graph,threads);md=MODES.index(mode);values=[];data=[]
    for r in records:
        d=SOURCES.index(r['source']);scale=folder/'scales'/(SOURCES[d]+'.npz')
        with scale.open('rb') as f:
            if file_digest(f,'sha256').hexdigest()!=spec['scales'][SOURCES[d]]:raise ValueError('Unexpected source scale fingerprint.')
        with np.load(scale,allow_pickle=False) as s:
            row=load_recording(r,s,mode);values.append(prepared(d,md,row['n'],row['b'],row['pop'],row['anchor'][md]))
            data.append((d,row,s['y_mean'],s['y_sd']))
    mix={k:np.concatenate([v[k] for v in values]) for k in values[0]}
    offsets=np.r_[0,np.cumsum([len(x['source']) for x in values])]
    out=np.concatenate([run.run(['forecast'],{k:v[i:i+256] for k,v in mix.items()})[0] for i in range(0,int(offsets[-1]),256)])
    result=[]
    for (d,row,mean,sd),lo,hi in zip(data,offsets[:-1],offsets[1:],strict=True):
        phys=out[lo:hi,:len(mean)]*sd+mean
        result.append(dict(source=SOURCES[d],inputs=mode,method='shared',windows=[
            dict(time_s=float(t),trial=int(tr),**report_values(d,v)) for t,tr,v in zip(row['time'],row['trial'],phys,strict=True)]))
    return result

if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('files',type=Path,nargs='*',default=[HERE/'examples/HVC.json'])
    p.add_argument('--inputs',choices=MODES,default='combined');p.add_argument('--threads',type=int,default=2)
    a=p.parse_args();print(json.dumps(predict([json.loads(f.read_bytes()) for f in a.files],a.inputs,threads=a.threads),indent=2,allow_nan=False))

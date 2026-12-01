"""Predict contact, lift, performed grip and later muscle activity from a saved observation."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
from forecast_model import GripForecast,MODES,MOVEMENT_SCALE

ROOT=Path(__file__).resolve().parent

def load(method=None,weights=None):
    info=json.loads((ROOT/"MODEL.json").read_bytes())
    if weights is not None:
        weights=Path(weights)
        note=weights.with_suffix(weights.suffix+".json")
        if note.is_file():
            trained=json.loads(note.read_bytes())
            with weights.open("rb") as f:
                if file_digest(f,"sha256").hexdigest()!=trained["sha256"]:raise ValueError("The fitted checkpoint differs from its record.")
            recorded=trained["family"]+"-"+trained["subset"]
            if method and method!=recorded:raise ValueError("The selected method differs from the fitted checkpoint.")
            method=recorded
        elif not method:
            raise ValueError("Supply --method to identify a custom checkpoint without a training record.")
    method=method or "transfer-pooled"
    if method not in info["fits"] and not (weights and method=="linear-box"):raise ValueError("Unknown model")
    if method=="linear-box":
        spec={"family":"linear"}
    else:
        spec=info["fits"][method]
    path=weights if weights is not None else ROOT/"weights"/(method+".safetensors")
    if weights is None:
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=spec["weights"]:raise ValueError("Checkpoint changed")
    state=load_file(str(path))
    priors={key[6:]:val.numpy() for key,val in state.items() if key.startswith("prior_")}
    model=GripForecast(info["widths"],priors,spec["family"])
    model.load_state_dict(state)
    model.box_only=method.endswith("-box")
    return model.eval()

def exact_scalar(value, allowed, name):
    v=np.asarray(value)
    if v.ndim!=0 or v.dtype.kind not in "iuf" or not np.isfinite(v.item()) or v.item() not in allowed:
        raise ValueError("Unsupported scalar "+name)
    return int(v.item())


def read_history(path):
    with np.load(path,allow_pickle=False) as f:
        x=np.asarray(f["observations"])
        if x.shape!=(8,396) or x.dtype.kind not in "iuf" or not np.isfinite(x).all():
            raise ValueError("Supply eight complete finite 396-feature rows")
        return x,exact_scalar(f["domain"],(0,1),"domain"),exact_scalar(f["issue_ms"],range(0,2401,100),"issue_ms")


@torch.inference_mode()
def forecast(model,observations,domain,issue_ms,mode):
    domain=exact_scalar(domain,(0,1),"domain");issue_ms=exact_scalar(issue_ms,range(0,2401,100),"issue_ms")
    if mode not in MODES:
        raise ValueError("Unknown source, time or signal selection")
    if domain==1 and model.box_only:raise ValueError("This checkpoint was fitted on Grasping Box alone.")
    x=np.asarray(observations,dtype=np.float32)
    if x.shape!=(8,sum(model.sizes)) or not np.isfinite(x).all():raise ValueError("Supply eight complete, finite feature rows")
    idx=torch.tensor([issue_ms//100])
    h,c,m,y=model(torch.from_numpy(x[None]),torch.tensor([domain]),idx,torch.tensor([list(MODES).index(mode)]))
    domains=[list(range(13)),[0,13,14,5,10]]
    names=["DA","BB","TB","ECR","ECU","EDC","FCR","FDS","FCU","APB","FDI","ADM","FPL","BR","FD-unspecified"]
    muscle_rows=x[-1,sum(model.sizes[:2]):sum(model.sizes[:3])].reshape(15,3)
    events=h[0].sigmoid().tolist()
    output={"events":events if domain==0 else events[:1],"muscle":m[0].tolist(),
            "recorded_muscles":[{"index":i,"name":names[i],"last_input_valid":bool(muscle_rows[i,2])} for i in domains[domain]]}
    if domain==0:output["task"]=c[0].softmax(-1).tolist()
    if domain==1:output["motion"]=(y[0]*torch.from_numpy(MOVEMENT_SCALE)).tolist()
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,nargs="?",default=ROOT/"example.npz")
    p.add_argument("--method",help="Registered method, or a family and subset for a custom checkpoint without a training record")
    p.add_argument("--weights",type=Path,help="Use a separate fitted checkpoint")
    p.add_argument("--signals",choices=list(MODES),default="muscle")
    a=p.parse_args();torch.set_num_threads(1)
    x,d,t=read_history(a.input)
    out=forecast(load(a.method,a.weights),x,d,t,a.signals)
    print(json.dumps(out,indent=2))

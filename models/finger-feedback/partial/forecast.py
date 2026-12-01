"""Predict the visible joint angles 0.30 seconds after an eight-observation camera history."""
from hashlib import file_digest
from pathlib import Path
import argparse
import json
import numpy as np
import torch
from safetensors.torch import load_file
from partial_model import HERE, PARENT, METHODS, initialize, predictions, tensor_history

def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def open_model(directory):
    spec=json.loads((directory/"partial.json").read_bytes())
    if (spec["version"],spec["horizon_ms"],spec["frames"],spec["spacing_ms"],spec["angles"],spec["methods"]) != (1,300,8,50,15,list(METHODS)):
        raise ValueError("The checkpoint belongs to a different forecast.")
    for file,key in ((PARENT/"attention.safetensors","finger_model_sha256"),(directory/"masked.safetensors","masked_sha256"),(directory/"linear.npz","linear_sha256")):
        if checksum(file)!=spec[key]:
            raise ValueError("Weights differ from the checkpoint manifest.")
    weights=np.asarray(spec["weights"],dtype="f4")
    if weights.shape!=(4,) or not np.isfinite(weights).all() or (weights<0).any() or abs(float(weights.sum())-1)>1e-6:
        raise ValueError("The four method weights must be nonnegative and add to one.")
    model=initialize(spec["loops"])
    model.load_state_dict(load_file(str(directory/"masked.safetensors")))
    with np.load(directory/"linear.npz",allow_pickle=False) as data:
        pair=tuple(torch.from_numpy(data[n]) for n in ("joint","cross"))
        if pair[0].shape!=(15,17) or pair[1].shape!=(241,15) or not all(torch.isfinite(p).all() for p in pair):
            raise ValueError("Incomplete linear forecast weights.")
        if not np.array_equal(data["prior"],model.core.prior[:15].numpy()):
            raise ValueError("The linear and temporal models have different training references.")
    return model.eval(),pair,torch.from_numpy(weights)

def forecast(history, checkpoint, include_hidden=False):
    q,valid=tensor_history(history)
    if len(q)!=1:raise ValueError("Supply a single history of eight observations.")
    model,linear,weights=checkpoint
    with torch.inference_mode():
        each=predictions(model,q,valid,linear)
        predicted=(each*weights[None,:,None]).sum(1)[0].tolist()
    flags=valid[0,-1].tolist()
    result={"horizon_ms":300,"visible_at_forecast_time":flags,
            "forecast_degrees":[v if present else None for v,present in zip(predicted,flags)]}
    if include_hidden:
        result["estimates_for_unobserved_joints_degrees"]=[None if present else v for v,present in zip(predicted,flags)]
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("history",type=Path,nargs="?",default=HERE/"example.json")
    p.add_argument("--checkpoint",type=Path,default=HERE/"checkpoint")
    p.add_argument("--include-hidden",action="store_true",help="Return separate estimates for currently invisible joints.")
    p.add_argument("--threads",type=int,default=1)
    args=p.parse_args()
    if args.threads<1:p.error("Use at least one CPU thread.")
    torch.set_num_threads(args.threads)
    history=json.loads(args.history.read_bytes())
    print(json.dumps(forecast(history,open_model(args.checkpoint),args.include_hidden),indent=2,allow_nan=False))

if __name__=="__main__":main()

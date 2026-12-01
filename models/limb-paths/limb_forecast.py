"""Forecast one wrist or ankle in the supplied coordinate frame and length unit."""
import argparse
import json
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
from network import MovementPath

FOLDER=Path(__file__).resolve().parent
LIMBS=("left wrist","right wrist","left ankle","right ankle")


def load_model(path=None):
    state=load_file(str(path or FOLDER/"path.safetensors"))
    model=MovementPath(state["ridge"],inherit=False)
    model.load_state_dict(state)
    return model.eval()


@torch.inference_mode()
def predict(model,movements,limb):
    x=np.asarray(movements,dtype=np.float32)
    if x.shape not in ((8,2),(8,3)) or not np.isfinite(x).all() or limb not in LIMBS:
        raise ValueError("Supply eight finite 40 ms displacement vectors and a listed wrist or ankle.")
    return model(torch.from_numpy(x[None]),torch.tensor([LIMBS.index(limb)]))[0].numpy()


def run(doc,model):
    positions=np.asarray(doc["positions"],dtype=np.float32)
    if positions.shape not in ((9,2),(9,3)) or not np.isfinite(positions).all():
        raise ValueError("Supply nine measured positions in time order. Missing points cannot start a forecast.")
    if doc.get("spacing_ms")!=40:raise ValueError("Positions must be spaced by 40 ms.")
    if not isinstance(doc.get("unit"),str) or not doc["unit"].strip():raise ValueError("Specify the unit used for all positions.")
    movement=predict(model,np.diff(positions,axis=0),doc["limb"])
    end=positions[-1]+np.cumsum(movement,axis=0)
    return {"limb":doc["limb"],"unit":doc["unit"],"horizons_ms":[100,200,300],
            "increment":movement.tolist(),"endpoint":end.tolist()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",nargs="?",type=Path,default=FOLDER/"example.json")
    p.add_argument("--weights",type=Path);p.add_argument("--out",type=Path)
    args=p.parse_args();torch.set_num_threads(2)
    value=json.dumps(run(json.loads(args.input.read_text()),load_model(args.weights)),indent=2,allow_nan=False)+"\n"
    if args.out:args.out.write_text(value)
    else:print(value,end="")

"""Run an output head fitted at a specified depth of the full finger Research Edition."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
sys.path.insert(0,str(PARENT))
from finger_input import observation,available
from fitted_compact import open_fit
from finger_model import MODES
from full_model import FingerResearch,digest


def load_research(joint,base,grip):
    spec=json.loads((PARENT/"research.json").read_text())
    if digest(PARENT/"attention.safetensors")!=spec["compact"]:
        raise ValueError("The compact input checkpoint has changed.")
    _,model,_,_=open_fit()
    return FingerResearch(joint.resolve(),base.resolve(),grip.resolve(),model,spec)


def load_heads(directory,depth):
    manifest=json.loads((directory/"checkpoint.json").read_text())
    if manifest["forecast_ms"]!=300 or manifest["modes"]!=["camera","band","all"]:
        raise ValueError("The head configuration belongs to a different task.")
    if digest(PARENT/"research.json")!=manifest["parent_research_sha256"]:
        raise ValueError("Use the finger Research Edition listed in the checkpoint.")
    p=directory/"heads.npz"
    if digest(p)!=manifest["heads_sha256"]:raise ValueError("The fitted head checksum differs.")
    chosen=manifest["selected_passes"] if depth is None else depth
    if type(chosen) is not int or chosen<1 or chosen not in manifest["fitted_passes"]:
        raise ValueError("Choose a fitted positive pass count from this checkpoint, or fit a head for the requested depth.")
    with np.load(p,allow_pickle=False) as weights:head=weights[str(chosen)]
    if head.shape!=(3,25,16) or head.dtype!=np.float32 or not np.isfinite(head).all():
        raise ValueError("Expected three finite 25-by-16 output heads in float32.")
    return chosen,head


def forecast(net,x,mode,depth,head):
    modes=["camera","band","all"]
    valid=[m for m in modes if available(x,MODES[m])]
    if mode!="each" and mode not in valid:raise ValueError("The history is missing a requested sensor.")
    if not valid:raise ValueError("The history has no supported sensor mode.")
    net.passes=depth
    results={}
    for i,m in enumerate(modes):
        if m not in valid or mode not in ("each",m):continue
        out=net.forecast(x,m,head[i])
        results[m]={"finger_degrees":out[:15].tolist(),"log_relative_band":float(out[15])}
    return {"passes":depth,"horizon_ms":300,"unavailable_modes":[m for m in modes if m not in valid],"outputs":results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path,nargs="?",default=PARENT/"research-example.json")
    p.add_argument("--joint",type=Path,required=True)
    p.add_argument("--grip",type=Path,required=True)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--checkpoint",type=Path,default=HERE)
    p.add_argument("--passes",type=int,help="Fitted recurrence depth. By default use the development selection.")
    p.add_argument("--mode",choices=("camera","band","all","each"),default="each")
    p.add_argument("--batch",action="store_true",help="Read a list of eight-frame histories and load the full backbone once.")
    args=p.parse_args()
    raw=np.load(args.input,allow_pickle=False) if args.input.suffix==".npy" else json.loads(args.input.read_text())
    histories=[observation(x) for x in raw] if args.batch else [observation(raw)]
    if not histories:p.error("The batch must contain at least one history.")
    depth,head=load_heads(args.checkpoint,args.passes)
    for x in histories:
        if args.mode!="each" and not available(x,MODES[args.mode]):p.error("A history is missing a requested sensor.")
        if not any(available(x,MODES[m]) for m in ("camera","band","all")):p.error("A history has no supported sensor mode.")
    net=load_research(args.joint,args.base,args.grip)
    result=[forecast(net,x,args.mode,depth,head) for x in histories]
    print(json.dumps({"records":result} if args.batch else result[0],allow_nan=False,indent=2))


if __name__=="__main__":main()

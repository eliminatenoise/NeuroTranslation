"""Use the full five-pass Research Edition to forecast one eight-frame hand history."""
import argparse
import json
from pathlib import Path
import numpy as np
from safetensors.torch import load_file

from finger_model import FingerModel,MODES
from finger_input import observation,available
from full_model import FingerResearch, digest

HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,nargs="?",default=HERE/"research-example.json")
    parser.add_argument("--joint",type=Path,required=True,help="Extracted NeuroTranslate-Joint-Research directory.")
    parser.add_argument("--grip",type=Path,required=True,help="Extracted NeuroTranslate-Grip-Recurrent-Update directory.")
    parser.add_argument("--base",type=Path,required=True,help="Directory containing the publisher’s native mixed-precision weights.")
    parser.add_argument("--mode",choices=("camera","band","all","each"),default="each")
    args=parser.parse_args()
    x=observation(np.load(args.input,allow_pickle=False) if args.input.suffix==".npy" else json.loads(args.input.read_text()))
    modes=("camera","band","all")
    usable=[mode for mode in modes if available(x,MODES[mode])]
    if args.mode!="each" and args.mode not in usable:parser.error("This input is missing a requested sensor.")
    if not usable:parser.error("This input contains no history for a supported mode.")
    spec=json.loads((HERE/"research.json").read_text());config=json.loads((HERE/"model.json").read_text())
    if digest(HERE/"attention.safetensors")!=spec["compact"] or digest(HERE/"research-heads.npz")!=spec["heads"]:
        raise ValueError("These model files belong to different releases.")
    state=load_file(str(HERE/"attention.safetensors"))
    model=FingerModel(state["prior"],config["loops"],config["indexed"])
    model.load_state_dict(state)
    net=FingerResearch(args.joint.resolve(),args.base.resolve(),args.grip.resolve(),model,spec)
    with np.load(HERE/"research-heads.npz",allow_pickle=False) as data:
        heads=data["fixed"]
    result={}
    for i,mode in enumerate(modes):
        if args.mode not in ("each",mode) or mode not in usable:continue
        y=net.forecast(x,mode,heads[i]);result[mode]={"finger_degrees":y[:15].tolist(),"log_relative_band":float(y[15])}
    print(json.dumps({"passes":net.passes,"horizon_ms":300,"unavailable_modes":[m for m in modes if m not in usable],"outputs":result},indent=2))


if __name__=="__main__":
    main()

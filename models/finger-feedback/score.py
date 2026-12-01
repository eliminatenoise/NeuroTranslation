"""Score the released forecasts on all five withheld participants."""
import argparse
import json
from pathlib import Path
import numpy as np
import torch

from finger_model import MODES
from fitted_compact import open_fit
from score_kernels import fixed, summarise, run, paired
from study_data import dataset

HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--threads",default=2,type=int)
    parser.add_argument("--fit-dir",type=Path,help="Score a new compact fit against holding on the same recordings.")
    args=parser.parse_args()
    if args.threads<1:parser.error("Use a positive CPU thread count.")
    torch.set_num_threads(args.threads);torch.set_num_interop_threads(1)
    config,model,prior,variant=open_fit(args.fit_dir)
    ridge=torch.from_numpy(np.fromfile(HERE/"ridge.bin","<f4").reshape(6,245,16))
    d=dataset(args.data,"test");scores={};camera=None
    for mode in MODES:
        for method in (("carry","attention") if args.fit_dir else ("carry","velocity","ridge","attention")):
            prediction=fixed(d,method,mode,model,prior,ridge,config["velocity_gain"])
            scores[method+"."+mode]=summarise(d,prediction)
            if mode=="camera" and method=="attention":camera=prediction
    for method,adaptive in (() if args.fit_dir else (("learned_motion",False),("calibrated",True))):
        values,_=run(d,camera,np.array(config["initial_coefficients"]),config["initial_count"],config["tau_seconds"],adaptive)
        scores[method+".camera"]=summarise(d,values)
    pairs={"attention_minus_carry":paired(scores["attention.camera"],scores["carry.camera"],"angle")}
    if args.fit_dir is None:
        pairs.update(selected_camera_minus_carry=paired(scores["calibrated.camera"],scores["carry.camera"],"angle"),
                     personalization_minus_fixed=paired(scores["calibrated.camera"],scores["learned_motion.camera"],"angle"))
    args.output.write_text(json.dumps({"variant":variant,"scores":scores,"comparisons":pairs},indent=2,allow_nan=False)+"\n")
    for name in ("carry.camera","ridge.camera","attention.camera","learned_motion.camera","calibrated.camera"):
        if name in scores:print(name,round(scores[name]["angle"],4),"degrees")


if __name__=="__main__":
    main()

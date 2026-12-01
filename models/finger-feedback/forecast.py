"""Forecast fifteen finger angles and one forearm signal from eight equally spaced observations."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from finger_input import observation,available
from fitted_compact import open_fit
from finger_model import MODES, anchor, ridge_forecast

DIRECTORY = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, help="JSON array or .npy recording history.")
    parser.add_argument("--mode", choices=list(MODES), default="camera")
    parser.add_argument("--fit-dir",type=Path,help="Use the weights and variant in a directory produced by train.py.")
    parser.add_argument("--method", choices=["attention", "ridge", "carry", "fixed-camera"], default="attention")
    args = parser.parse_args()
    path = args.input or DIRECTORY / "example.json"
    data = np.load(path, allow_pickle=False) if path.suffix == ".npy" else json.loads(path.read_text())
    x = observation(data)
    if not available(x,MODES[args.mode]):
        parser.error("This history is missing a sensor requested by the selected mode.")
    if args.fit_dir is not None and args.method not in ("attention","carry"):
        parser.error("A new compact fit provides attention and hold forecasts. Run the released ridge or fixed-camera comparator without --fit-dir.")
    if args.method == "fixed-camera" and args.mode != "camera":
        parser.error("Use --mode camera for a fixed camera forecast.")
    config,model,prior,variant=open_fit(args.fit_dir)
    with torch.inference_mode():
        torch.set_num_threads(1)
        history = torch.from_numpy(x[None])
        mode = torch.tensor([list(MODES).index(args.mode)])
        carry = anchor(history,mode,prior)
        if args.method == "carry":
            y = carry[0].numpy()
        elif args.method == "ridge":
            weights = np.fromfile(DIRECTORY/"ridge.bin",dtype="<f4").reshape(6,245,16)
            y = ridge_forecast(history,mode,prior,torch.from_numpy(weights))[0].numpy()
        else:
            y = model(history,mode)[0].numpy()
            if args.method == "fixed-camera":
                if not (x[:,43] == 1).all():
                    parser.error("A fixed camera forecast needs all eight camera frames.")
                q = x[:,:15]
                v = np.stack((q[7]-q[6],q[6]-q[5],(q[5]-q[3])/2,(q[3]-q[0])/3,y[:15]-q[7]),axis=1)
                weights = np.asarray(config["initial_coefficients"])
                y[:15] = np.clip(q[7]+25*(np.clip(v/25,-3,3)*weights).sum(1),0,180)
    print(json.dumps({"method":args.method,"mode":args.mode,"variant":variant,"horizon_ms":300,"finger_degrees":y[:15].tolist(),
                      "log_relative_band":float(y[15]),"band_relative_amplitude":float(np.expm1(y[15]))},indent=2))


if __name__ == "__main__":
    main()

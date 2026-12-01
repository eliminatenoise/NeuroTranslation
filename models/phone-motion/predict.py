"""Run the compact movement forecast on a saved input or an archived phone track."""

import argparse
from pathlib import Path
import json

import numpy as np
import torch
from safetensors.torch import load_file

from model_arch import KneeForecast

HERE = Path(__file__).resolve().parent


def parse_input(raw):
    if raw.get("format") != "neurotranslate-phone-knee-1":
        raise ValueError("Unknown input format. Export one knee input from the movement viewer.")
    values = [np.asarray(raw[k], dtype=np.float32) for k in ("tokens", "recent_mm", "phase")]
    if any(v.shape != s or not np.isfinite(v).all() for v, s in zip(values, ((8, 64), (16,), (3,)))):
        raise ValueError("Supply eight rows of 64 camera features, 16 recent differences and three phase values.")
    return values


def controls(recent, phase, spec):
    return np.array([0, recent[3], recent @ np.asarray(spec["ridge"]), phase[0]], np.float32)


def calculate(raw, model_file=None):
    tokens, recent, phase = parse_input(raw)
    spec = json.loads((HERE / "MODEL.json").read_text())
    physical = controls(recent, phase, spec)
    model = KneeForecast().eval()
    model.load_state_dict(load_file(str(model_file or HERE / "camera.safetensors")))
    with torch.inference_mode():
        value = float(model(torch.from_numpy(tokens[None]), torch.from_numpy(physical[None]))[0])
    return {"forecast_mm": value, "no_movement_mm": 0, "recent_velocity_mm": float(physical[1]),
            "recent_linear_mm": float(physical[2]), "earlier_repetition_mm": float(physical[3]),
            "horizon_seconds": 4 / 30, "positive_direction": "up"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    inputs = p.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--input", type=Path, help="A knee-input.json saved from the viewer.")
    inputs.add_argument("--phone-csv", type=Path, help="A filtered, single-person YOLO pose CSV at 30 Hz.")
    p.add_argument("--calibration-trc", type=Path, help="The early optical calibration recording in metres.")
    p.add_argument("--view", choices=("front", "side"))
    p.add_argument("--knee", choices=("left", "right"), default="left")
    p.add_argument("--frame", type=int, help="Phone frame at issue. Default: first eligible frame.")
    p.add_argument("--save-input", type=Path, help="Save the exact prepared model input.")
    p.add_argument("--weights", type=Path, help="An alternative fitted camera.safetensors.")
    args = p.parse_args()
    torch.set_num_threads(1)
    if args.input:
        raw = json.loads(args.input.read_bytes())
    else:
        if args.view is None or args.calibration_trc is None:
            p.error("A phone CSV needs --view and --calibration-trc.")
        from preprocess import prepare
        raw = prepare(args.phone_csv, args.calibration_trc, args.knee, args.view, args.frame)
    if args.save_input:
        with args.save_input.open("x") as f:
            json.dump(raw, f, allow_nan=False)
            f.write("\n")
    print(json.dumps(calculate(raw, args.weights), allow_nan=False))


if __name__ == "__main__":
    main()

"""Forecast the next tenth of a second of single-plate vertical impulse."""

import argparse
from functools import lru_cache
import json
import math
import os
from pathlib import Path
from types import SimpleNamespace

for pool in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
             "BLIS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[pool]="1"

import numpy as np

HERE=Path(__file__).resolve().parent
PAST_CENTERS_MS = np.arange(-150, 0, 20, dtype=np.float64)
FUTURE_CENTERS_MS = np.arange(10, 101, 20, dtype=np.float64)

def force_baselines(visible):
    hold = np.maximum(visible[:, -1], 0) * 0.1
    centers = PAST_CENTERS_MS[:visible.shape[1]][-3:]
    centered = centers - centers.mean()
    observed = visible[:, -3:]
    slope = observed @ centered / (centered @ centered)
    future_force = observed.mean(axis=1, keepdims=True) + slope[:, None] * (FUTURE_CENTERS_MS - centers.mean())
    trend = np.maximum(future_force, 0).sum(axis=1) * 0.02
    return hold, trend


def switched_forecast(force, gap, threshold, manifest, predictor, comparator, mixed):
    visible = force[:, :{0: 8, 80: 4}[gap]].astype(np.float32).astype(np.float64)
    hold, trend = comparator.force_baselines(visible)
    if gap == 0:
        return trend, np.zeros(len(force),dtype=bool)
    loaded = force[:, 3] >= threshold
    prediction = hold.copy()
    if loaded.any():
        prediction[loaded] = predictor.forecast(
            manifest, mixed["recipe"], mixed["arm"], mixed["loops"], visible[loaded], None, gap
        )
    return prediction, loaded

@lru_cache
def model():
    import force_model
    force_model.configure_cpu()
    return force_model


def run_loaded(*args):
    return model().forecast(*args)


def read_case(case):
    raw = case.get("force_N") if isinstance(case,dict) else None
    if not isinstance(raw,list) or len(raw)!=8:
        raise ValueError("Supply eight 20 ms force means in force_N.")
    if raw[4:] == [None] * 4:
        gap = 80
        visible = raw[:4]
    else:
        gap = 0
        visible = raw
    if any(type(value) not in (int,float) or not math.isfinite(value) for value in visible):
        raise ValueError("Use finite numbers, with null allowed only in all of the last four positions.")
    if not all(abs(value)<=np.finfo(np.float32).max for value in visible):
        raise ValueError("A force value exceeds FP32 range.")
    return visible+[0.]* (8-len(visible)),gap


def predict(cases):
    if not cases:
        raise ValueError("Supply at least one force history.")
    parsed = [read_case(case) for case in cases]
    manifest = json.loads((HERE/"checkpoint.json").read_bytes())
    output = [None] * len(parsed)
    for gap in (0,80):
        indexes = [index for index,(_, mode) in enumerate(parsed) if mode==gap]
        if not indexes:
            continue
        values = np.asarray([parsed[index][0] for index in indexes],dtype=np.float64)
        estimates, loaded = switched_forecast(
            values,gap,manifest["force_gate_N"],manifest,SimpleNamespace(forecast=run_loaded),
            SimpleNamespace(force_baselines=force_baselines),manifest["mixed_method"],
        )
        for index, estimate, used_model in zip(indexes,estimates,loaded,strict=True):
            method = "recent_trend" if gap==0 else "mixed_activity" if used_model else "hold_steady"
            output[index] = {"gap_ms":gap, "forecast_duration_ms":100, "forecast_N_s":float(estimate),
                             "method":method}
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="JSON force history or list of histories. See example.json.")
    args=parser.parse_args()
    try:
        payload=json.loads(args.input.read_bytes())
        many=isinstance(payload,list)
        output=predict(payload if many else [payload])
        print(json.dumps(output if many else output[0],indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,RuntimeError,ImportError,OverflowError) as error:
        parser.exit(1,f"Forecast failed. {error}\n")


if __name__=="__main__":
    main()

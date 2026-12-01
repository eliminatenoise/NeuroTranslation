"""Forecast a sequence of finger angles, refit the mixture or score the published test participants."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from blend import EXPERTS, combine, fitted_weights, past_costs
from fitted_compact import open_fit
from score_kernels import fixed, run
from study_data import dataset

DIR = Path(__file__).resolve().parent


def checkpoint():
    config, model, prior, _ = open_fit()
    ridge = torch.from_numpy(np.fromfile(DIR/"ridge.bin", dtype="<f4").reshape(6, 245, 16))
    return config, model, prior, ridge


def experts(data, base):
    config, model, prior, ridge = base
    values = {name: fixed(data, name, "camera", model, prior, ridge) for name in ("carry","ridge","attention")}
    values["calibrated"], _ = run(data, values["attention"], np.asarray(config["initial_coefficients"]),
                                  config["initial_count"], config["tau_seconds"])
    return np.stack([values[name][:, :15] for name in EXPERTS], axis=2)


def validate_settings(config):
    def positive(x):
        return type(x) in (int, float) and np.isfinite(x) and x>0
    if (not isinstance(config,dict) or config.get("experts")!=list(EXPERTS)
            or type(config.get("forecast_ms")) not in (int,float) or config["forecast_ms"]!=300
            or type(config.get("shared_hand")) is not bool):
        raise ValueError("Use the three named experts, a 300 ms horizon and a true or false shared_hand setting.")
    prior=config.get("prior")
    if (not isinstance(prior,list) or len(prior)!=15 or not all(
            isinstance(row,list) and len(row)==3 and all(positive(v) for v in row) and abs(sum(row)-1)<1e-6 for row in prior)):
        raise ValueError("Expected three positive weights adding to one for each of the fifteen finger joints.")
    if not all(positive(config.get(k)) for k in ("memory_seconds","temperature_deg")):
        raise ValueError("Memory and temperature must be finite positive numbers.")
    return np.asarray(prior,dtype="f8")


def predict(data, base, config):
    weights = validate_settings(config)
    inputs = experts(data, base)
    memory, temperature = config["memory_seconds"], config["temperature_deg"]
    costs = past_costs(data["x"], data["key"], inputs, memory)
    return {"carry": inputs[:,:,0], "calibrated": inputs[:,:,2], "fitted_blend": combine(inputs,weights),
            "recent_error_blend": combine(inputs,weights,costs,temperature,config["shared_hand"])}


def mean_error(data, prediction, eligible):
    error = np.abs(prediction - data["y"][:,:15]).mean(1,dtype="f8")
    people = data["key"][:,1]
    return float(np.mean([error[eligible & (people==who)].mean() for who in np.unique(people)]))


def train(directory, base, memories, temperatures):
    data=dataset(directory,"fit")
    eligible=data["mask"][:,0] & data["guard"]
    inputs=experts(data,base)
    samples=[]
    for who in np.unique(data["key"][:,1]):
        indices=np.flatnonzero(eligible & (data["key"][:,1]==who))
        samples.extend(indices[np.linspace(0,len(indices)-1,min(1024,len(indices)),dtype=int)])
    prior=fitted_weights(inputs[samples],data["y"][samples,:15])
    data=dataset(directory,"development");inputs=experts(data,base)
    eligible=data["mask"][:,0] & data["guard"]
    candidates=[]
    for memory in memories:
        costs=past_costs(data["x"],data["key"],inputs,memory)
        for temperature in temperatures:
            for shared in (False,True):
                out=combine(inputs,prior,costs,temperature,shared)
                candidates.append((mean_error(data,out,eligible),memory,temperature,shared))
    _,memory,temperature,shared=min(candidates,key=lambda x:x[0])
    return {"title":"Finger forecast mixture","forecast_ms":300,"experts":list(EXPERTS),"prior":prior.tolist(),
            "memory_seconds":memory,"temperature_deg":temperature,"shared_hand":shared}


def sequence(rows):
    if not isinstance(rows,list):
        raise ValueError("Supply a JSON list of angle rows at 50 ms intervals.")
    frames=[];times=[];history=[];last=-4
    for tick,row in enumerate(rows):
        if row is None:
            history.clear();last=tick-4;continue
        q=np.asarray(row,dtype="f4")
        if q.shape!=(15,) or not np.isfinite(q).all() or (q<0).any() or (q>180).any():
            raise ValueError(f"Frame {tick} must contain fifteen bend angles between zero and 180 degrees or be null.")
        history.append(q);history=history[-8:]
        if len(history)==8 and tick-last>=4:
            frame=np.zeros((8,46),np.float32);frame[:,:15]=history;frame[:,43]=1
            frames.append(frame);times.append(tick);last=tick
    key=np.zeros((len(times),4),dtype=int);key[:,3]=times
    return {"x":np.asarray(frames,np.float32).reshape(-1,8,46),"key":key}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads",type=int,default=2)
    sub=parser.add_subparsers(dest="action",required=True)
    replay=sub.add_parser("forecast",help="Forecast one recorded hand at 20 frames per second.")
    replay.add_argument("input",type=Path)
    evaluate=sub.add_parser("score",help="Compare the methods on the five published test participants.")
    evaluate.add_argument("--data",type=Path,required=True)
    for cmd in (replay,evaluate):cmd.add_argument("--config",type=Path,default=DIR/"motion-blend.json")
    fit=sub.add_parser("fit",help="Train initial weights and choose adaptation settings from the prepared data.")
    fit.add_argument("--data",type=Path,required=True)
    fit.add_argument("--memory",type=float,nargs="+",default=[.5,2.,8.,32.])
    fit.add_argument("--temperature",type=float,nargs="+",default=[.5,2.,8.])
    fit.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.threads<1:parser.error("Choose at least one CPU thread.")
    torch.set_num_threads(args.threads);torch.set_num_interop_threads(1)
    base=checkpoint()
    if args.action=="fit":
        if not all(np.isfinite(x) and x>0 for x in [*args.memory,*args.temperature]):parser.error("Use finite positive tuning values.")
        config=train(args.data,base,args.memory,args.temperature)
        args.output.write_text(json.dumps(config,indent=2,allow_nan=False)+"\n")
        return
    config=json.loads(args.config.read_text())
    validate_settings(config)
    if args.action=="score":
        data=dataset(args.data,"test");eligible=data["mask"][:,0]&data["guard"]
        values=predict(data,base,config)
        report={"people":len(np.unique(data["key"][:,1])),"scored_windows":int(eligible.sum()),
                "mean_absolute_error_degrees":{k:mean_error(data,v,eligible) for k,v in values.items()}}
    else:
        data=sequence(json.loads(args.input.read_text()))
        vals=predict(data,base,config) if len(data["x"]) else {}
        report={"horizon_ms":300,"forecasts":[{"issued_ms":int(t*50),"target_ms":int(t*50+300),
                "finger_degrees":{n:v[i].tolist() for n,v in vals.items()}} for i,t in enumerate(data["key"][:,3])]}
    print(json.dumps(report,allow_nan=False))


if __name__=="__main__":
    main()

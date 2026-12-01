"""Recompute the seven-person muscle forecast comparison using only NumPy."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def participant_errors(ids, target, prefixes, subset):
    people = {}
    for lab, person in np.unique(ids[:, :2], axis=0):
        selected = subset & (ids[:, 0] == lab) & (ids[:, 1] == person)
        y = target[selected]
        valid = np.isfinite(y)
        counts = valid.sum(0)
        channels = counts > 0
        if not channels.any():
            raise ValueError("A participant has no eligible muscle readings")
        results = {}
        for name, predictions in prefixes.items():
            cells = predictions[selected]
            if not np.isfinite(cells[valid]).all():
                raise ValueError("A prediction is missing for an available measurement")
            absolute = np.where(valid, np.abs(y-cells), 0.)
            channel_mean = absolute[:, channels].sum(0, dtype=np.float64) / counts[channels]
            results[name] = float(channel_mean.mean())
        people[(int(lab), int(person))] = results
    return people


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=HERE/"forecasts.npz")
    parser.add_argument("--subset", choices=["all", "previous-126", "additional-1176"], default="all")
    parser.add_argument("--difference", nargs=2, metavar=("METHOD", "REFERENCE"),
                        help="Report the paired error difference with a participant bootstrap interval")
    args = parser.parse_args()
    with np.load(args.file, allow_pickle=False) as packet:
        ids, target, previous = packet["source_trial_ids"], packet["measured_log_relative_rms"], packet["previous_subset"]
        preds = {key.removeprefix("forecast_"): packet[key] for key in packet.files if key.startswith("forecast_")}
    if ids.shape != (1302,4) or len(np.unique(ids,axis=0))!=len(ids) or target.shape!=(1302,15) or previous.sum()!=126:
        raise ValueError("The file does not match this evaluation cohort")
    subset = np.ones(len(ids),bool) if args.subset=="all" else previous if args.subset=="previous-126" else ~previous
    people = participant_errors(ids, target, preds, subset)
    labs = sorted({lab for lab,_ in people})
    lab_means = {lab: {m: np.mean([v[m] for (l,_),v in people.items() if l==lab]) for m in preds} for lab in labs}
    values = {m: float(np.mean([s[m] for s in lab_means.values()])) for m in preds}
    result = {"trials":int(subset.sum()),"measured_cells":int(np.isfinite(target[subset]).sum()),"balanced_mae":values}
    if args.difference:
        a,b=args.difference
        if a not in preds or b not in preds:parser.error("Available methods: "+", ".join(preds))
        rng=np.random.default_rng(2026112901)
        means=[]
        for lab in labs:
            deltas=[v[a]-v[b] for (l,_),v in people.items() if l==lab]
            means.append(rng.choice(deltas,(20000,len(deltas)),replace=True).mean(1))
        result["difference"]={"method":a,"reference":b,"mae_difference":values[a]-values[b],
             "paired_person_resample_95pct":np.quantile(np.mean(means,axis=0),[.025,.975]).tolist()}
    print(json.dumps(result,allow_nan=False,indent=2))


if __name__=="__main__":
    main()

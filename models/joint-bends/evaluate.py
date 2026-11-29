"""Recompute the first-laboratory comparison from the matched Fitness rows."""

from collections import defaultdict
import argparse
import json
from pathlib import Path

import numpy as np


def scores(ids,estimated,measured):
    differences=estimated.astype(float)-measured[:,:,None]
    error=np.stack((abs(differences[:,0]),abs(differences[:,1]),
                    abs(differences[:,1]-differences[:,0])),axis=1)
    parts={}
    for k in np.unique(ids[:,:4],axis=0):
        rows=np.all(ids[:,:4]==k,axis=1)
        parts[tuple(k)]=np.mean(error[rows],axis=0)
    for _ in range(4):
        groups=defaultdict(list)
        for key,value in parts.items():groups[key[:-1]].append(value)
        parts={k:np.mean(v,axis=0) for k,v in groups.items()}
    return parts[()]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",type=Path,help="The supplied fitness-test.npz beside this script.")
    args=parser.parse_args()
    with np.load(args.rows,allow_pickle=False) as f:
        result=scores(f["ids"],f["forecast"],f["measured"])
    methods=json.loads((Path(__file__).resolve().parent/"scores.json").read_bytes())["methods"]
    print(json.dumps(dict(zip(methods,result.T.tolist(),strict=True)),indent=2))

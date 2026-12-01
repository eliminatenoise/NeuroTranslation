"""Read a verified split from the downloadable feature archive."""
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np

def open_packets(root,split):
    root=Path(root)
    index=json.loads((root/"INDEX.json").read_bytes())
    if split not in ("fit","development"):raise ValueError("Unknown fitting split")
    columns={}
    for r in index[split]:
        name=r["file"]
        if Path(name).name!=name:raise ValueError("Invalid packet name")
        path=root/split/name
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=r["sha256"]:raise ValueError(path)
        with np.load(path,allow_pickle=False) as f:
            for k in f.files:columns.setdefault(k,[]).append(f[k])
    result={k:np.concatenate(v) for k,v in columns.items()}
    if len(np.unique(result["key"],axis=0))!=len(result["key"]):raise ValueError("Duplicate trial")
    return result

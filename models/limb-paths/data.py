from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
STUDY=HERE
SEED=292030
DATA_DIR=HERE/"NeuroTranslate-Limb-Path-Data"
def prepare(role,answers=True):
    manifest=read(DATA_DIR/"sources.json");recordings=[]
    for site in ("way","cmu"):
        name=site+"-"+role+".npz";row=manifest["files"][name]
        doc=load(DATA_DIR/name,row["sha256"])
        if not answers:doc.pop("y",None)
        doc["scheduled"]=row["scheduled_in_prepared_recordings"];recordings.append(doc)
    return recordings

def read(path):return json.loads(Path(path).read_text())

def write(path,obj):
    path=Path(path);temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n");temp.replace(path)

def sha(path):
    with Path(path).open("rb") as f:return file_digest(f,"sha256").hexdigest()

def load(path,checksum):
    if sha(path)!=checksum:raise ValueError("Source checksum mismatch: "+str(path))
    with np.load(path,allow_pickle=False) as z:return dict(z)

def unit_weights(d):
    """Equal each group, each recording in the group, and each limb in a recording."""
    w=np.zeros(len(d["x"]),dtype=float)
    groups=np.unique(d["group"])
    for g in groups:
        group=np.flatnonzero(d["group"]==g)
        records=np.unique(d["record"][group])
        for r in records:
            rec=group[d["record"][group]==r]
            limbs=np.unique(d["limb"][rec])
            for j in limbs:
                ids=rec[d["limb"][rec]==j]
                w[ids]=1/(len(groups)*len(records)*len(limbs)*len(ids))
    return w

def summaries(d,predictions):
    """Equal the declared independent units for each horizon with measured answers."""
    result={}
    for step in range(3):
        seen=np.isfinite(d["y"][:,step]).all(1)
        if not seen.any():continue
        subset={k:v[seen] for k,v in d.items() if isinstance(v,np.ndarray)}
        w=unit_weights(subset)
        rows={}
        for key,val in predictions.items():
            error=np.linalg.norm(val[seen,step]-subset["y"][:,step],axis=1)
            individual={str(g):float(np.average(error[subset["group"]==g],weights=w[subset["group"]==g]))
                        for g in np.unique(subset["group"])}
            rows[key]={"mean":float(w@error.astype(float)),"individual":individual}
        result[str((step+1)*100)]={"scored":int(seen.sum()),"groups":len(individual),"methods":rows}
    return result

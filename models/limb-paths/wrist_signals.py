"""Optional three-interval forecasts from human WAY-format wrist, muscle, grip and scalp measurements."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys
import numpy as np
import torch
from limb_forecast import FOLDER,load_model,predict

SLOTS=[2,16,17,6,9]
NAMES=["anterior_deltoid","brachioradialis","flexor_digitorum","common_extensor_digitorum","first_dorsal_interosseous"]


def normalize(raw,mu,sd):
    observed=np.isfinite(raw)
    return np.column_stack((np.clip(np.where(observed,(raw-mu)/sd,0),-8,8),observed))


def values(row,key,width):
    a=np.asarray(row[key],dtype=np.float32)
    if a.shape!=(8,width) or np.isinf(a).any():raise ValueError(f"{key} requires eight rows of {width} numbers. Use null for a missing channel.")
    return a


def native_for_recording(folder,base,doc,mode):
    folder=folder.resolve()
    binding=json.loads((FOLDER/"research-source.json").read_text())
    for name,expected in binding["code"].items():
        with (folder/name).open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=expected:raise ValueError("Research package differs at "+name)
    sys.path.insert(0,str(folder))
    from contexts import context_blocks
    from recording import load_recording
    from research import ResearchBackbone
    manifest=json.loads((folder/"MODEL.json").read_text())
    with np.load(folder/"scales/WAY.npz") as scale:
        measurements=load_recording(doc,dict(scale),mode)
    context,mapping=context_blocks(2,measurements)
    engine=ResearchBackbone(folder,base,manifest,4)
    encoded=engine.state("frozen_native",context,{"body":1,"combined":2}[mode],5)
    return encoded[mapping].numpy()


def forecast_recording(doc,mode,research_folder=None,base=None):
    if doc.get("format")!=1 or doc.get("source")!="WAY" or doc.get("history_end_ms")!=[-280,-240,-200,-160,-120,-80,-40,0]:
        raise ValueError("Supply a WAY recording in the documented eight-bin format.")
    rows=doc["windows"];times=np.array([r["time_s"] for r in rows],float)
    if not len(times) or not np.isfinite(times).all() or np.any(np.diff(times)<=0):raise ValueError("Supply ordered recording windows.")
    if mode not in ("body","combined") or ((research_folder is None)!=(base is None)):
        raise ValueError("Use body or combined signals. Full readout needs both the Research folder and the publisher base.")
    states=native_for_recording(research_folder,base,doc,mode) if research_folder else None
    local=states is None
    w=np.load(FOLDER/"signals.npz");s=np.load(FOLDER/"scale.npz")
    prefix=mode+("_local_" if local else "_native_")
    model=load_model();result=[]
    for i,r in enumerate(rows):
        b=values(r,"body",22);side="right wrist"
        if not np.isfinite(b[:,19:22]).all():
            result.append({"time_s":r["time_s"],"available":False,"reason":"Incomplete wrist movement history"});continue
        xb=normalize(b,s["b_mean"][2],s["b_sd"][2]);blocks=[]
        arrays=[(xb,22)]
        if mode=="combined":
            n=values(r,"neural",64)
            if not np.isfinite(n).any():raise ValueError("Combined mode needs an observed scalp signal. Choose body for a missing scalp stream.")
            arrays.append((normalize(n,s["n_mean"][2],s["n_sd"][2]),64))
        for v,size in arrays:
            blocks.extend((v[:,:size].reshape(4,2,size).mean(1).ravel(),v[:,size:].mean(0)))
        if states is not None:blocks.append((states[i]-w[mode+"_centre"])@w[mode+"_projection"].T)
        x=np.concatenate(blocks);active=w[prefix+"active"]
        z=np.r_[1.,np.clip((x[active]-w[prefix+"mu"][active])/w[prefix+"sd"][active],-8,8)]
        ymean,ysd=s["y_mean"][2],s["y_sd"][2]
        muscles=np.where(np.isfinite(b[-1,SLOTS]),(b[-1,SLOTS]-ymean[SLOTS])/ysd[SLOTS],0)
        grip=b[-1,18] if np.isfinite(b[-1,18]) else ymean[18]
        baseline=np.column_stack((predict(model,b[:,19:22],side),np.repeat(np.r_[muscles,grip][None],3,axis=0)))
        fitted=baseline+(z@w[prefix+"weights"]).reshape(3,9)
        segments=[]
        for j,v in enumerate(fitted):
            muscle=v[3:8]*ysd[SLOTS]+ymean[SLOTS]
            segments.append({"interval_ms":[100*j,100*(j+1)],"wrist_increment_mm":v[:3].tolist(),
                "grip_source_GF_N":float(v[8]),"grip_compression_N":-float(v[8]),
                "muscle_RMS_source_units":dict(zip(NAMES,muscle.tolist()))})
        result.append({"time_s":r["time_s"],"available":True,"segments":segments})
    return {"mode":mode,"method":"current signals" if local else "current signals and full five-pass context",
            "windows":result}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path)
    p.add_argument("--mode",choices=["body","combined"],default="body");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--research-folder",type=Path);p.add_argument("--base",type=Path)
    a=p.parse_args()
    value=forecast_recording(json.loads(a.input.read_text()),a.mode,a.research_folder,a.base)
    a.out.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")

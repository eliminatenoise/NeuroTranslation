"""Reproduce the compact and physical test forecasts from the two original recording archives."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from safetensors.torch import load_file
import torch

from model_arch import KneeForecast
from predict import HERE
from prepare_training import member_map
from preprocess import ACTION, VIEWS, CalibrationExcerpt, NumberedRows, align, inputs, read_phone, read_optical


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera-zip",type=Path,required=True)
    p.add_argument("--marker-zip",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--weights",type=Path,default=HERE/"camera.safetensors")
    p.add_argument("--threads",type=int,default=4)
    a=p.parse_args()
    if a.threads<1:p.error("Choose a positive thread count.")
    a.out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(a.threads);torch.set_num_interop_threads(1)
    net=KneeForecast().eval();net.load_state_dict(load_file(str(a.weights)))
    spec=json.loads((HERE/"MODEL.json").read_bytes())
    persons=set(spec["participants"]["test"])
    groups=[];predictions=[];keys=[];admitted=total_views=0
    with ZipFile(a.camera_zip) as photo,ZipFile(a.marker_zip) as lab:
        camera_files=member_map(photo,".csv")
        markers=member_map(lab,".trc")
        for (person,action,_),member in sorted(markers.items()):
            if person not in persons:continue
            early,_=read_optical(CalibrationExcerpt(lab,member),member)
            for vi,view in enumerate(VIEWS):
                total_views+=1
                camera=read_phone(photo,camera_files[person,action,view])
                match=align(camera[:,:,1].astype(float),early[:,:,1].astype(float))
                if not match["eligible"]:continue
                admitted+=1
                for knee in (0,1):
                    result=inputs(camera,early[:34*30,:,1],{"view":view,"lag":match["lag"]},knee)
                    if result is None:continue
                    frame,token,recent,replay,_cal=result
                    phys=np.stack((np.zeros(len(frame)),recent[:,3],recent@spec["ridge"],replay[:,0]),axis=1).astype(np.float32)
                    with torch.inference_mode():
                        pred=torch.cat([net(torch.from_numpy(token[i:i+512]),torch.from_numpy(phys[i:i+512]))
                                       for i in range(0,len(token),512)]).numpy()
                    identity=(person,ACTION.index(action),vi,knee)
                    keys.append(np.column_stack((np.broadcast_to(identity,(len(frame),4)),frame)))
                    predictions.append(np.column_stack((phys,pred)))
                    groups.append((identity,match["lag"],member,len(frame)))
        if not predictions:raise ValueError("No view supplied a usable clock and camera history.")
        ids=np.concatenate(keys);pred=np.concatenate(predictions)
        # Write every prediction before opening any marker samples in the scoring interval.
        np.savez_compressed(a.out/"issued.npz",ids=ids,forecasts=pred)
        begin=scored=0; per={}; missing=[]; current=None
        for identity,lag,member,count in groups:
            if member!=current:
                try:marker,_=read_optical(lab,member)
                except ValueError as exc:
                    if str(exc)!="Optical frame numbers and times failed validation.":raise
                    observed=NumberedRows(lab,member)
                    marker,_=read_optical(observed,member)
                    missing.append({"person":identity[0],"activity":ACTION[identity[1]],**observed.info})
                current=member
            end=begin+count
            ticks=ids[begin:end,4]+lag
            ok=(ticks>=0)&(ticks+4<len(marker))
            mm=marker[:,8+identity[3],1].astype(float)
            t=ticks[ok]
            y=mm[t+4]-mm[t]
            valid=np.isfinite(y)
            if valid.any():
                per[identity]=np.abs(pred[begin:end][ok][valid]-y[valid,None]).mean(axis=0)
                scored+=int(valid.sum())
            begin=end
    if not per:raise ValueError("None of the issued forecasts has a later marker measurement.")
    for _ in range(3):
        parts=defaultdict(list)
        for key,errors in per.items():parts[key[:-1]].append(errors)
        per={key:np.mean(values,axis=0) for key,values in parts.items()}
    result={"methods":["no_movement","last_velocity","recent_linear","past_phase","shared_attention"],
            "mean_absolute_error_mm":np.mean(list(per.values()),axis=0).tolist(),
            "people":len(per),"per_person_mm":{str(key[0]):v.tolist() for key,v in per.items()},
            "issued":len(ids),"scored":scored,"admitted_views":admitted,"available_views":total_views,"short_exports":missing}
    (a.out/"scores.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()

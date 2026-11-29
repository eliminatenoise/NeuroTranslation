"""Compute new fitting states from the original full model and prepared sensor recordings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import sys
import numpy as np
import torch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from study_data import dataset
from full_model import FingerResearch,digest
from fitted_compact import open_fit


def rows_for(data,n):
    rows=[]
    for who in np.unique(data["key"][:,1]):
        members=np.flatnonzero(data["key"][:,1]==who)
        for bucket in np.array_split(members,n):
            if len(bucket):
                rows.append(min(bucket,key=lambda i:sha256(b"finger-native-20261129/"+data["key"][i].astype("<i4").tobytes()).digest()))
    return {k:v[rows] for k,v in data.items()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("joint","base","grip","data","output"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--passes",nargs="+",type=int,required=True)
    args=p.parse_args()
    if len(set(args.passes))!=len(args.passes) or any(d<1 for d in args.passes):p.error("Choose distinct positive pass counts.")
    _,compact,_,_=open_fit()
    spec=json.loads((HERE.parent/"research.json").read_text())
    if digest(HERE.parent/"attention.safetensors")!=spec["compact"]:
        raise ValueError("The compact input checkpoint differs from the parent Research Edition.")
    net=FingerResearch(args.joint.resolve(),args.base.resolve(),args.grip.resolve(),compact,spec)
    result={}
    with torch.no_grad():
        for split,count in (("fit",8),("development",6)):
            data=rows_for(dataset(args.data,split),count)
            for name in ("key","y","mask","guard"):result[split+"_"+name]=data[name]
            n=len(data["key"])
            result[split+"_local"]=np.empty((n,3,8),np.float32)
            result[split+"_anchor"]=np.empty((n,3,16),np.float32)
            for d in args.passes:result[f"{split}_depth{d}"]=np.empty((n,3,16),np.float32)
            for i,x in enumerate(data["x"]):
                for j,mode in enumerate(("camera","band","all")):
                    tokens,near,anchor=net.observation(x,mode)
                    result[split+"_local"][i,j]=near.numpy();result[split+"_anchor"][i,j]=anchor.numpy()
                    for depth in args.passes:
                        net.passes=depth
                        result[f"{split}_depth{depth}"][i,j]=net.encoded(tokens).numpy()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=args.output.parent,delete=False) as temp:
        np.savez_compressed(temp,**result)
        temp.flush();os.fsync(temp.fileno())
    os.replace(temp.name,args.output)


if __name__=="__main__":main()

"""Refit a compact model using the released training and development participants."""
import argparse
from pathlib import Path
import json
import os
from hashlib import file_digest
import numpy as np
import torch
from safetensors.torch import save_file

from fit_kernels import SEED, NAMES, VARIANTS, configure, net, prior_for, tensor, validation, groups, draw, step, balanced_rows
from study_data import dataset


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True,help="New directory for this fit.")
    parser.add_argument("--variant",choices=VARIANTS,default="recurrent")
    parser.add_argument("--threads",type=int,default=8)
    parser.add_argument("--device",default="cpu")
    args=parser.parse_args()
    if args.threads<1:parser.error("Use a positive CPU thread count.")
    args.output.mkdir(parents=True,exist_ok=False)
    configure(args.threads)
    normal=dataset(args.data,"fit"); extra=dataset(args.data,"fit",True); development=dataset(args.data,"development")
    indices=balanced_rows(development["key"],256,SEED+3)
    development={k:v[indices] for k,v in development.items()}
    a,b,v=[tensor(item,args.device) for item in (normal,extra,development)]
    primary,additional=groups(normal["key"]),groups(extra["key"])
    model=net(args.variant,prior_for(normal)).to(args.device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.0008,weight_decay=.001)
    rng=np.random.default_rng(SEED+11)
    best=float("inf");selected=0;count=0;stall=0;reductions=0;trace=[]
    while True:
        count+=1;model.train()
        ia=draw(primary,96,rng);ib=draw(additional,32,rng)
        modes=torch.as_tensor(np.r_[rng.integers(6,size=96),np.full(32,NAMES.index("band"))],device=args.device)
        step(model,optimizer,{k:z[ia] for k,z in a.items()},{k:z[ib] for k,z in b.items()},modes,VARIANTS[args.variant][1])
        if count%100:continue
        model.eval();score,metrics=validation(model,v,development)
        previous=best
        if score<best:
            best,selected=score,count
            temp=args.output/"weights.new"
            save_file({k:z.detach().cpu().contiguous() for k,z in model.state_dict().items()},str(temp))
            os.replace(temp,args.output/"weights.safetensors")
        stall=0 if score<previous-.0005 else stall+1
        trace.append({"step":count,"score":score,"metrics":metrics,"learning_rate":optimizer.param_groups[0]["lr"]})
        print(count,score,flush=True)
        if stall>=4 and reductions==2:break
        if stall>=4:
            for group in optimizer.param_groups:group["lr"]/=3
            reductions+=1;stall=0
    with (args.output/"weights.safetensors").open("rb") as f:checksum=file_digest(f,"sha256").hexdigest()
    result={"variant":args.variant,"best":best,"selected_step":selected,"terminal_step":count,"trace":trace,"weights_sha256":checksum}
    (args.output/"fit.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main()

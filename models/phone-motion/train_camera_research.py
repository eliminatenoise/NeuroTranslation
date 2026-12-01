"""Continue a camera recurrent checkpoint using measured vertical displacement examples."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from safetensors.torch import load_file, save_file
import torch
from torch.nn import functional as F

from predict import controls, parse_input
from precision import MasterAdamW
from research_knee import ResearchKnee


def digest(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("examples","joint","base","extension","out"):
        p.add_argument("--"+opt,type=Path,required=True)
    p.add_argument("--steps",type=int,default=1)
    a=p.parse_args()
    if a.steps<1 or a.out.exists():
        p.error("Choose positive steps and a new output folder.")
    examples=json.loads(a.examples.read_bytes())["examples"]
    if not examples:
        p.error("Supply at least one paired camera input and measured displacement.")
    prepared=[]
    for item in examples:
        raw=item["input"]
        _,recent,phase=parse_input(raw)
        c=raw["native_context"]
        token=np.asarray(c["tokens"],np.float32)
        if (token.shape!=(8,64) or not np.isfinite(token).all() or not isinstance(c["frame"],int)
            or not isinstance(raw["issue_frame"],int) or c["frame"]>raw["issue_frame"] or not np.isfinite(item["measured_mm"])):
            raise ValueError("Each example needs a finite observed outcome and a valid earlier context.")
        prepared.append((token,recent,phase,float(item["measured_mm"])))
    net=ResearchKnee(a.joint.resolve(),a.base.resolve(),a.extension.resolve())
    previous=load_file(str(a.extension/"camera-recurrent.safetensors"))
    shared={k:net.net.named[k] for k in previous if k!="knee_camera.weight"}
    for v in shared.values():v.requires_grad_(True)
    net.camera.weight.requires_grad_(True)
    master=MasterAdamW(shared,lr=.000005)
    coef=torch.nn.Parameter(torch.tensor(net.coef,dtype=torch.float32))
    opt=torch.optim.AdamW([net.camera.weight,coef],lr=.00015,weight_decay=0,foreach=False)
    completed=0
    old_optimizer=a.extension/"optimizer.pt"
    if "optimizer_sha256" in net.config:
        if digest(old_optimizer)!=net.config["optimizer_sha256"]:
            raise ValueError("The previous optimizer differs from its saved fingerprint.")
        saved=torch.load(old_optimizer,map_location="cpu",weights_only=True)
        if saved["examples"]!=digest(a.examples):
            raise ValueError("Resume with the same examples in the same order.")
        with torch.no_grad():
            for k,v in saved["masters"].items():master.copies[k].copy_(v)
        master.optimizer.load_state_dict(saved["native_optimizer"])
        opt.load_state_dict(saved["camera_optimizer"])
        completed=saved["completed"]
    losses=[]
    for step in range(completed,completed+a.steps):
        inputs,recent,phase,y=prepared[step%len(prepared)]
        phys=controls(recent,phase,net.spec)
        local=np.r_[1,phys[1:]/50,recent[[0,3,7,15]]/50,phase[1]/50,phase[2]].clip(-6,6).astype(np.float32)
        local=torch.from_numpy(local)
        master.zero_grad();opt.zero_grad(set_to_none=True)
        context=net.context(torch.from_numpy(inputs[None]))[0]
        design=torch.cat((local,(local[:,None]*context[None,:]).flatten()))
        forecast=torch.as_tensor(phys[3])+50*(design@coef).clamp(-3,3)
        loss=F.smooth_l1_loss(forecast/40,torch.tensor(y,dtype=torch.float32)/40,beta=.2)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(list(shared.values()),1)
        torch.nn.utils.clip_grad_norm_([net.camera.weight,coef],1)
        master.step();opt.step()
        losses.append(float(loss.detach()))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=a.out.parent) as temp:
        dest=Path(temp)/"fit";dest.mkdir()
        shutil.copyfile(a.extension/"camera-start.safetensors",dest/"camera-start.safetensors")
        for n in ("NOTICE.md","APACHE-2.0.txt","PROJECT-CODE-LICENSE.txt","SIMPLE.md","TECHNICAL.md","README.md","PRIOR-MODEL-CREDITS.md"):
            if (a.extension/n).is_file():shutil.copyfile(a.extension/n,dest/n)
        state={**{k:v.detach().contiguous() for k,v in shared.items()},"knee_camera.weight":net.camera.weight.detach().contiguous()}
        changed=sum(int((v!=previous[k]).sum()) for k,v in state.items())
        save_file(state,str(dest/"camera-recurrent.safetensors"))
        torch.save({"examples":digest(a.examples),"completed":completed+a.steps,
                    "masters":{k:v.detach() for k,v in master.copies.items()},
                    "native_optimizer":master.optimizer.state_dict(),"camera_optimizer":opt.state_dict()},dest/"optimizer.pt")
        info={**net.config,"adapted_coefficients":coef.detach().tolist(),"updated_sha256":digest(dest/"camera-recurrent.safetensors"),
              "optimizer_sha256":digest(dest/"optimizer.pt"),"parent_weights_sha256":net.config["updated_sha256"],
              "completed_additional_updates":completed+a.steps,"changed_values_this_run":changed,
              "optimizer_precision":master.readback()}
        (dest/"research.json").write_text(json.dumps(info,indent=2,allow_nan=False)+"\n")
        if a.out.exists():raise FileExistsError(a.out)
        dest.rename(a.out)
    print(json.dumps({"completed":completed+a.steps,"changed":changed,"loss":losses}))


if __name__=="__main__":
    main()

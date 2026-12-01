"""Run the original recurrent Research Edition with the joint-bend input and fitted weights."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from safetensors.torch import load_file
import torch
from torch import nn
from torch.nn import functional as F

from bend import HERE, input_row, local_features, physical
from train import digest


class ResearchBend:
    def __init__(self, joint, base, extension, method="readout", threads=4):
        self.info=json.loads((extension/"research.json").read_bytes())
        if method not in self.info["coefficients"]:raise ValueError("Unknown recurrent method.")
        if digest(joint/"MODEL.json")!=self.info["starting_joint_manifest"]:
            raise ValueError("Different joint Research Edition.")
        manifest=json.loads((joint/"MODEL.json").read_bytes())
        sys.path.insert(0,str(joint.resolve()))
        from research import ResearchBackbone
        self.net=ResearchBackbone(joint,base,manifest,threads)
        self.camera=nn.Linear(64,96,bias=False)
        prior=manifest["research"]["methods"]["native"]
        self.extension=extension
        with torch.no_grad():
            for k,v in self.checked(joint/prior["state"],self.info["starting_joint_parameters"]).items():
                self.net._copy(k,v)
        self.projection=self.checked(joint/prior["head"],self.info["projection"])["project.weight"][:12].float()
        self.spec=json.loads((HERE/"MODEL.json").read_bytes())
        self.select(method)

    @staticmethod
    def checked(path,fingerprint):
        if digest(path)!=fingerprint:raise ValueError("Changed model file "+path.name)
        return load_file(str(path))

    @torch.no_grad()
    def select(self,method):
        if method not in self.info["coefficients"]:raise ValueError("Unknown recurrent method.")
        if method=="adapted":
            state=self.checked(self.extension/"bend-recurrent.safetensors",self.info["adapted_weight"])
            self.camera.weight.copy_(state.pop("bend_camera.weight"))
        else:
            state=self.checked(self.extension/"previous-camera.safetensors",self.info["previous_camera"])
            del state["knee_camera.weight"]
            self.camera.load_state_dict(self.checked(self.extension/"starting-input.safetensors",self.info["starting_input"]))
        for k,v in state.items():self.net._copy(k,v)
        self.coef=np.asarray(self.info["coefficients"][method],float)

    def context(self,x):
        b=self.net.base
        evidence=self.net.bridge.output(torch.tanh(self.camera(x)))
        ages=torch.as_tensor(np.log1p((10+np.arange(14,-1,-2))/30/.02),dtype=x.dtype)
        timed=evidence+b.time_projection(ages[:,None])[None]
        q=b.query.expand(len(x),-1,-1)
        hidden=torch.cat((timed,q),dim=1)
        data=torch.cat((evidence,torch.zeros_like(q)),dim=1)
        observed=torch.ones(hidden.shape[:2],dtype=torch.bool)
        observed[:,-1]=False
        z=b.backbone(hidden,data,observed,passes=self.info["passes"]).last_hidden_state[:,-1].float()
        return torch.tanh(F.linear(F.layer_norm(z,(z.shape[-1],)),self.projection))

    @torch.inference_mode()
    def predict(self,raw):
        x,b,j=input_row(raw)
        past=raw["recurrent_context"]
        if not isinstance(past.get("frame"),int) or not isinstance(raw.get("camera_frame"),int) or past["frame"]>raw["camera_frame"]:
            raise ValueError("The recurrent camera context must precede or coincide with this issue.")
        earlier=np.asarray(past["tokens"],np.float32)
        if earlier.shape!=(8,64) or not np.isfinite(earlier).all():raise ValueError("Incomplete recurrent camera history.")
        z=self.context(torch.from_numpy(earlier[None])).numpy()[0]
        options=physical(x,b,j,self.spec)
        local=local_features(x,b,options)[0]
        features=np.r_[local,(local[:,None]*z[None,:]).ravel()]
        return np.clip(options[0,:,-1]+60*(features@self.coef[j//2]),0,180)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--joint",type=Path,required=True)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--extension",type=Path,required=True)
    p.add_argument("--method",choices=("native","readout","adapted"),default="readout")
    a=p.parse_args()
    state=ResearchBend(a.joint,a.base,a.extension,a.method)
    result=state.predict(json.loads(a.input.read_bytes()))
    print(json.dumps({"at_camera_centre_deg":float(result[0]),"later_bend_deg":float(result[1]),
                      "change_deg":float(result[1]-result[0]),"passes":state.info["passes"]}))

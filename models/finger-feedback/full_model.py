"""Run the original five-pass Research Edition with a finger-observation input and a fitted output."""
from pathlib import Path
from hashlib import file_digest
import json
import sys
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import load_file
from finger_model import MODES

def digest(path):
    with Path(path).open("rb") as stream:return file_digest(stream,"sha256").hexdigest()

def projection(a,b,seed):
    return torch.from_numpy(np.random.default_rng(seed).normal(0,a**-.5,(a,b)).astype("f4"))

class FingerResearch:
    def __init__(self,joint,base,grip_update,model,spec):
        if digest(joint/"MODEL.json")!=spec["joint_manifest"] or digest(grip_update/"updated-state.safetensors")!=spec["initial_delta"]:
            raise ValueError("The selected starting checkpoints differ")
        j=json.loads((joint/"MODEL.json").read_bytes())
        for name,code in j["research"]["files"].items():
            if digest(joint/name)!=code:raise ValueError(joint/name)
        sys.path.insert(0,str(joint))
        from research import ResearchBackbone
        self.full=ResearchBackbone(joint,base,j,threads=4)
        self.compact=model.eval().requires_grad_(False)
        self.passes=spec["passes"]
        with torch.no_grad():
            for n,v in load_file(str(joint/j["research"]["methods"]["native"]["state"])).items():self.full._copy(n,v)
            base_values=load_file(str(grip_update/"updated-state.safetensors"))
            self.mapping=torch.nn.Parameter(base_values.pop("grip_input").clone())
            for n,v in base_values.items():self.full._copy(n,v)
        self.full.base.requires_grad_(False);self.full.bridge.requires_grad_(False)
        self.trainable={k:self.full.named[k] for k in base_values};self.trainable["finger_input"]=self.mapping
        self.from_hidden=projection(2304,16,spec["seed"]+41)
        self.from_local=projection(48,8,spec["seed"]+42)

    @torch.no_grad()
    def observation(self,x,mode):
        a=torch.from_numpy(np.array(x,dtype=np.float32,copy=True))[None]
        m=torch.tensor([list(MODES).index(mode)])
        tokens=self.compact.tokens(a,m);z=tokens
        for _ in range(self.compact.loops):
            for block in self.compact.blocks:z=block(z)
        local=torch.tanh(self.compact.norm(z[:,-1])@self.from_local)[0]
        anchor=self.compact(a,m)[0]
        return tokens[0].contiguous(),local,anchor

    def encoded(self,tokens):
        net=self.full;b=net.base
        evidence=net.bridge.output(torch.tanh(tokens[None]@self.mapping))
        ages=torch.log1p(torch.arange(7,-1,-1).float()*.05/.02);query=b.query
        x=torch.cat((evidence+b.time_projection(ages[:,None])[None],query),1)
        e=torch.cat((evidence,torch.zeros_like(query)),1)
        mask=torch.ones(x.shape[:2],dtype=torch.bool);mask[:,-1]=False
        z=b.backbone(x,e,mask,passes=self.passes).last_hidden_state[:,-1].float()
        return torch.tanh(F.layer_norm(z,(2304,))@self.from_hidden)[0]

    def restore(self,values):
        with torch.no_grad():
            for k,v in values.items():
                p=self.trainable[k]
                if p.shape!=v.shape or p.dtype!=v.dtype:raise ValueError(k)
                p.copy_(v)

    def forecast(self,x,mode,head):
        with torch.no_grad():
            t,local,anchor=self.observation(x,mode);z=self.encoded(t)
            return corrected(anchor.numpy(),np.r_[1.,local.numpy(),z.numpy()],head)

def corrected(anchor,design,weights):
    delta=design@weights
    result=anchor+delta*np.asarray([25.]*15+[.5]);result[...,:15]=np.clip(result[...,:15],0,180);result[...,15]=np.maximum(0,result[...,15])
    return result

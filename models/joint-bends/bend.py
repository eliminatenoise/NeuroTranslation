"""Read the compact joint-bend model from a saved camera history."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent


class TemporalBlock(nn.Module):
    def __init__(self, width=48):
        super().__init__()
        self.norm1 = nn.LayerNorm(width)
        self.qkv = nn.Linear(width, 3 * width)
        self.proj = nn.Linear(width, width)
        self.norm2 = nn.LayerNorm(width)
        self.ff = nn.Sequential(nn.Linear(width, width * 2), nn.GELU(), nn.Linear(width * 2, width))

    def forward(self, x):
        batch, steps, width = x.shape
        q, k, v = self.qkv(self.norm1(x)).reshape(batch, steps, 3, 4, width // 4).permute(2, 0, 3, 1, 4).unbind(0)
        x = x + self.proj(F.scaled_dot_product_attention(q,k,v).transpose(1,2).reshape(batch,steps,width))
        return x + self.ff(self.norm2(x))


class BendModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.input = nn.Linear(64,48)
        self.position = nn.Parameter(torch.randn(8,48)*.025)
        self.blocks = nn.ModuleList([TemporalBlock(),TemporalBlock()])
        self.norm = nn.LayerNorm(48)
        self.gate = nn.Linear(48,10)
        self.correction = nn.Linear(48,2)
        with torch.no_grad():
            self.gate.weight.zero_()
            self.gate.bias.copy_(torch.tensor([-1.,0.,-2.,0.,2.]*2))
            self.correction.weight.zero_()
            self.correction.bias.zero_()

    def forward(self,tokens,controls):
        x=self.input(tokens)+self.position
        for layer in self.blocks:
            x=layer(x)
        state=self.norm(x[:,-1])
        mixture=self.gate(state).reshape(-1,2,5).softmax(-1)
        return ((mixture*controls).sum(-1)+45*torch.tanh(self.correction(state))).clamp(0,180)


def physical(tokens, observations, joint, spec):
    config=spec["controls"]["elbow" if joint<2 else "knee"]
    b=np.asarray(observations,np.float32)
    x=np.column_stack((np.ones(len(b)),tokens[:,-1],tokens.mean(1),tokens[:,-1]-tokens[:,0],
                       b[:,:3]/90,b[:,3:])).astype(np.float32)
    corrected=np.clip(b[:,0,None]+60*(x@np.asarray(config["coefficients"])),0,180)
    return np.stack((np.broadcast_to(config["mean"],(len(b),2)),np.stack((b[:,0],b[:,0]),1),
                    np.stack((b[:,0],b[:,1]),1),np.stack((b[:,0],b[:,2]),1),corrected),axis=2).astype(np.float32)


def input_row(raw):
    if raw.get("format")!="neurotranslate-bend-input-1" or type(raw.get("joint")) is not int or not 0<=raw["joint"]<4:
        raise ValueError("Supply an exported elbow or knee input.")
    x,b=np.asarray(raw["tokens"],np.float32),np.asarray(raw["controls"],np.float32)
    if x.shape!=(8,64) or b.shape!=(5,) or not np.isfinite(x).all() or not np.isfinite(b).all():
        raise ValueError("Supply eight rows of 64 camera features and five angle controls.")
    return x[None],b[None],raw["joint"]


def local_features(x,b,options):
    return np.column_stack((np.ones(len(b)),b[:,:3]/90,b[:,3:],options[:,:,-1]/90,
                            x[:,:,[61]][:,[0,3,5,7],0])).astype(np.float32)


def restored(path=HERE/"bend.safetensors"):
    model=BendModel().eval()
    model.load_state_dict(load_file(str(path)))
    return model


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--weights",type=Path,default=HERE/"bend.safetensors")
    a=p.parse_args()
    torch.set_num_threads(1)
    spec=json.loads((HERE/"MODEL.json").read_bytes())
    x,b,j=input_row(json.loads(a.input.read_bytes()))
    options=physical(x,b,j,spec)
    with torch.inference_mode():
        answer=restored(a.weights)(torch.from_numpy(x),torch.from_numpy(options))[0].tolist()
    print(json.dumps({"at_camera_centre_deg":answer[0],"later_bend_deg":answer[1],
                      "change_deg":answer[1]-answer[0],"later_seconds_from_camera_centre":7/15}))

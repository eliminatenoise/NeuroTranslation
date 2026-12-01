"""A shared temporal model for observed finger angles and forearm signal amplitude."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from joint_arch import TemporalBlock

MODES={"camera":(1,0,0),"band":(0,1,0),"camera-band":(1,1,0),"band-inertial":(0,1,1),"all":(1,1,1),"inertial":(0,0,1)}
FLAGS=torch.tensor(list(MODES.values()),dtype=torch.float32)
RAW_WIDTH=46
FEATURES=61

def encode(x,mode,indexed=True):
    flags=x[:,:,43:46]*FLAGS.to(x.device)[mode,None,:]
    camera,band,imu=flags.split(1,dim=-1)
    q=x[:,:,:15]
    dq=torch.cat((torch.zeros_like(q[:,:1]),q[:,1:]-q[:,:-1]),1)
    qmask=torch.cat((torch.zeros_like(camera[:,:1]),camera[:,1:]*camera[:,:-1]),1)
    return torch.cat(((q-90).div(90)*camera,(dq/25).clamp(-4,4)*qmask,
        x[:,:,15:23].clamp(0,7)*band,x[:,:,23:31].clamp(0,7)*band*(1 if indexed else 0),
        (x[:,:,31:43]/3.).clamp(-5,5)*imu,flags),dim=-1)

def anchor(x,mode,prior):
    flags=x[:,-1,43:46]*FLAGS.to(x.device)[mode]
    return torch.cat((torch.where(flags[:,0:1]>0,x[:,-1,:15],prior[:15]),
                      torch.where(flags[:,1:2]>0,x[:,-1,17:18],prior[15:])),dim=1)

def clamp_forecast(q):
    return torch.cat((q[:,:15].clamp(0,180),q[:,15:].clamp_min(0)),dim=1)

class FingerModel(nn.Module):
    def __init__(self,prior,loops=1,indexed=True):
        super().__init__()
        self.ingress=nn.Linear(FEATURES,48)
        self.times=nn.Parameter(torch.zeros(8,48))
        self.blocks=nn.ModuleList([TemporalBlock(48),TemporalBlock(48)])
        self.norm=nn.LayerNorm(48);self.head=nn.Linear(48,16)
        nn.init.normal_(self.times,std=.025)
        nn.init.normal_(self.head.weight,std=.002);nn.init.zeros_(self.head.bias)
        self.register_buffer("prior",torch.as_tensor(prior,dtype=torch.float32))
        self.register_buffer("scale",torch.tensor([25.]*15+[.5]))
        self.loops=loops;self.indexed=indexed

    def tokens(self,x,mode):
        return self.ingress(encode(x,mode,self.indexed))+self.times

    def forward(self,x,mode):
        z=self.tokens(x,mode)
        for _ in range(self.loops):
            for block in self.blocks:z=block(z)
        return clamp_forecast(anchor(x,mode,self.prior)+self.head(self.norm(z[:,-1]))*self.scale)

def objective(pred,y,mask):
    error=F.smooth_l1_loss((pred-y)/torch.tensor([25.]*15+[.5],device=y.device),torch.zeros_like(pred),reduction="none",beta=.45)
    angular=error[:,:15].mean(1);electrical=error[:,15]
    return (angular*mask[:,0]).sum()/mask[:,0].sum().clamp_min(1)+(electrical*mask[:,1]).sum()/mask[:,1].sum().clamp_min(1)

def linear_features(x,mode,indexed=True):
    z=encode(x,mode,indexed)
    return torch.cat((torch.ones((len(x),1),device=x.device),z[:,-1],z[:,-1]-z[:,-3],z[:,-1]-z[:,0],z.mean(1)),dim=1)

def ridge_forecast(x,mode,prior,coef):
    design=linear_features(x,mode)
    delta=torch.bmm(design[:,None,:],coef[mode]).squeeze(1)
    return clamp_forecast(anchor(x,mode,prior)+delta)

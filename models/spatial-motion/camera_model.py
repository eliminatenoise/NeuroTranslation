"""Predict the scale-free 2-D change of one tracked body point."""

import torch
from torch import nn
from torch.nn import functional as F

class MotionBlock(nn.Module):
    def __init__(self,width=32):
        super().__init__()
        self.norm1=nn.LayerNorm(width);self.qkv=nn.Linear(width,width*3)
        self.mix=nn.Linear(width,width);self.norm2=nn.LayerNorm(width)
        self.ff1=nn.Linear(width,width*2);self.ff2=nn.Linear(width*2,width)
    def forward(self,x):
        b,t,d=x.shape
        q,k,v=self.qkv(self.norm1(x)).reshape(b,t,3,4,d//4).permute(2,0,3,1,4).unbind(0)
        attention=F.scaled_dot_product_attention(q,k,v).transpose(1,2).reshape(b,t,d)
        x=x+self.mix(attention)
        return x+self.ff2(F.gelu(self.ff1(self.norm2(x))))

class CameraMotion(nn.Module):
    def __init__(self,ridge,width=32):
        super().__init__()
        self.register_buffer("ridge",torch.as_tensor(ridge,dtype=torch.float32).reshape(6,5,4))
        self.input=nn.Linear(21,width)
        self.blocks=nn.ModuleList([MotionBlock(width),MotionBlock(width)])
        self.norm=nn.LayerNorm(width);self.gains=nn.Linear(width,4)
        nn.init.zeros_(self.gains.weight);nn.init.zeros_(self.gains.bias)
    def tokens(self,f):
        x=self.input(f)
        for layer in self.blocks:x=layer(x)
        return self.norm(x)
    def forward(self,f,v,joint):
        alpha=self.ridge[joint//2]+.75*torch.tanh(self.gains(self.tokens(f)))
        return (alpha.unsqueeze(-1)*v).sum((1,2))

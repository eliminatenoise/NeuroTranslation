"""Shared two-layer temporal attention block."""
import math
import torch
from torch import nn
from torch.nn import functional as F

class Block(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.norm1=nn.LayerNorm(width);self.qkv=nn.Linear(width,width*3);self.proj=nn.Linear(width,width)
        self.norm2=nn.LayerNorm(width);self.ff=nn.Sequential(nn.Linear(width,width*2),nn.GELU(),nn.Linear(width*2,width))
    def forward(self,x):
        b,t,d=x.shape
        q,k,v=self.qkv(self.norm1(x)).reshape(b,t,3,4,d//4).permute(2,0,3,1,4).unbind(0)
        mixed=F.scaled_dot_product_attention(q,k,v).transpose(1,2).reshape(b,t,d)
        x=x+self.proj(mixed)
        return x+self.ff(self.norm2(x))

"""A single temporal transformer for these brain, muscle, movement and sound observations."""
import math
import torch
from torch import nn
from torch.nn import functional as F


class TemporalBlock(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.norm1=nn.LayerNorm(width);self.qkv=nn.Linear(width,width*3);self.proj=nn.Linear(width,width)
        self.norm2=nn.LayerNorm(width);self.ff=nn.Sequential(nn.Linear(width,width*2),nn.GELU(),nn.Linear(width*2,width))

    def forward(self,x):
        batch,time,width=x.shape
        q,k,v=self.qkv(self.norm1(x)).reshape(batch,time,3,4,width//4).permute(2,0,3,1,4).unbind(0)
        mixed=F.scaled_dot_product_attention(q,k,v).transpose(1,2).reshape(batch,time,width)
        x=x+self.proj(mixed)
        return x+self.ff(self.norm2(x))

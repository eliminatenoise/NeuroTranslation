"""Shared temporal residual model for recorded neural activity, muscle voltage and grasp outcomes."""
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

class GraspNet(nn.Module):
    def __init__(self,width=48):
        super().__init__()
        self.width=width
        self.neural=nn.Parameter(torch.randn(3,128,width)/math.sqrt(128))
        self.body=nn.Parameter(torch.randn(3,44,width)/math.sqrt(44))
        self.domain=nn.Embedding(3,width);self.mode=nn.Embedding(3,width)
        self.times=nn.Parameter(torch.randn(8,width)*.025)
        self.blocks=nn.ModuleList([Block(width),Block(width)])
        self.norm=nn.LayerNorm(width)
        self.readout=nn.Parameter(torch.zeros(3,width,86));self.bias=nn.Parameter(torch.zeros(3,86))
    def encode(self,n,b,domain,mode):
        x=torch.bmm(n,self.neural[domain])*(mode!=1)[:,None,None]+torch.bmm(b,self.body[domain])*(mode!=0)[:,None,None]
        x=x+self.domain(domain)[:,None]+self.mode(mode)[:,None]+self.times[None]
        for block in self.blocks:x=block(x)
        return self.norm(x[:,-1])
    def forward(self,n,b,domain,mode,anchor):
        x=self.encode(n,b,domain,mode)
        return anchor+torch.bmm(x[:,None],self.readout[domain]).squeeze(1)+self.bias[domain]

def masked_loss(pred,y,mask,domain):
    e=F.smooth_l1_loss(pred,y,reduction='none',beta=.25)
    group_losses=[];weights=[]
    for lo,hi,w,domain_ok in ((0,18,.7,torch.ones_like(domain,dtype=torch.bool)),(18,19,.15,domain==2),(19,22,.15,domain==2),(22,86,.3,domain!=2)):
        m=mask[:,lo:hi];which=domain_ok&m.any(-1);group_losses.append((e[:,lo:hi]*m).sum(-1)/m.sum(-1).clamp_min(1));weights.append(w*which)
    loss=torch.stack(group_losses,1);w=torch.stack(weights,1);ok=w.sum(1)>0
    return ((loss*w).sum(1)/w.sum(1).clamp_min(1e-8))[ok].mean()

"""Recurrently attend to recent changes of direction and combine measured displacement vectors."""
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from safetensors.torch import load_file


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


def primitives(x):
    shape=(len(x),3,x.shape[-1])
    return {"hold":np.zeros(shape,dtype=x.dtype),
            "last_velocity":np.repeat((2.5*x[:,-1])[:,None],3,axis=1),
            "recent_velocity":np.repeat((2.5*x[:,-3:].mean(1))[:,None],3,axis=1)}


class MovementPath(nn.Module):
    def __init__(self,ridge,inherit=True):
        super().__init__()
        self.input=nn.Linear(8,48)
        self.position=nn.Parameter(torch.zeros(8,48))
        self.part=nn.Embedding(2,48)
        self.blocks=nn.ModuleList([TemporalBlock(48),TemporalBlock(48)])
        self.norm=nn.LayerNorm(48)
        self.coefficients=nn.Linear(48,3)
        nn.init.zeros_(self.coefficients.weight);nn.init.zeros_(self.coefficients.bias)
        self.register_buffer("ridge",torch.as_tensor(ridge,dtype=torch.float32))
        if inherit:
            state=load_file(str(Path(__file__).resolve().with_name("initial-attention.safetensors")))
            self.position.data.copy_(state["times"])
            for i,block in enumerate(self.blocks):
                prefix=f"blocks.{i}."
                block.load_state_dict({k.removeprefix(prefix):v for k,v in state.items() if k.startswith(prefix)})
            self.norm.load_state_dict({k[5:]:v for k,v in state.items() if k.startswith("norm.")})

    def forward(self,x,limb):
        # Gram matrix is unchanged under a change of orthonormal axes. Normalising
        # its trace also removes a uniform change of length unit.
        G=torch.bmm(x,x.transpose(1,2))
        scale=G.diagonal(dim1=1,dim2=2).mean(1)[:,None,None]
        gram=G/torch.where(scale>0,scale,torch.ones_like(scale))
        kind=limb//2
        z=self.input(gram)+self.position+self.part(kind)[:,None]
        for _ in range(2):
            for block in self.blocks:z=block(z)
        coeff=self.ridge[kind]+self.coefficients(self.norm(z)).transpose(1,2)
        return torch.bmm(coeff,x)


def linear(x,limb,coeff):
    return np.einsum("nhi,nid->nhd",coeff[limb//2],x,optimize=True)


def planes(x,y,rng):
    # An orthographic plane is an augmentation; real perspective is assessed separately.
    direction=torch.from_numpy(rng.normal(size=(len(x),3)).astype("f4"))
    direction=direction/torch.linalg.vector_norm(direction,dim=1,keepdim=True).clamp_min(1e-8)
    def project(z):
        n=direction[:,None]
        return z-(z*n).sum(-1,keepdim=True)*n
    return project(x),project(y)

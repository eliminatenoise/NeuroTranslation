"""A recurrent sensor encoder with unit-specific outputs and optional object context."""
from pathlib import Path
import sys
import torch
from torch import nn
from safetensors.torch import load_file
from data import F,H
PREVIOUS=Path(__file__).resolve().parents[2]/'starting'
from temporal import TemporalBlock
CONTEXT=10
class LoadMotionNet(nn.Module):
    def __init__(self,initial=None,autoregressive=False):
        super().__init__();width=48
        self.input=nn.Linear(F*4,width);self.position=nn.Parameter(torch.zeros(8,width))
        self.blocks=nn.ModuleList([TemporalBlock(width) for _ in range(2)]);self.norm=nn.LayerNorm(width)
        self.domain=nn.Embedding(3,width);self.context=nn.Linear(CONTEXT,width,bias=False)
        self.autoregressive=autoregressive;size=10 if autoregressive else 30
        self.readout=nn.Parameter(torch.zeros(3,width,size));self.bias=nn.Parameter(torch.zeros(3,size))
        if autoregressive:
            self.lead=nn.Embedding(3,width);self.previous=nn.Linear(10,width,bias=False)
        if initial:
            w=load_file(str(initial))
            with torch.no_grad():self.position.copy_(w['position'])
            for k,block in enumerate(self.blocks):
                p=f'blocks.{k}.';block.load_state_dict({n[len(p):]:v for n,v in w.items() if n.startswith(p)})
            self.norm.load_state_dict({n[5:]:v for n,v in w.items() if n.startswith('norm.')})
    def tokens(self,x,d,context):
        return self.input(x)+self.position+self.domain(d)[:,None]+self.context(context)[:,None]
    def forward(self,x,d,context,passes,anchor):
        z=self.tokens(x,d,context)
        for _ in range(passes):
            for layer in self.blocks:z=layer(z)
        h=self.norm(z[:,-1]+.25*z.mean(1));w=self.readout[d];b=self.bias[d]
        if not self.autoregressive:return anchor+(torch.bmm(h[:,None],w)[:,0]+b).reshape(-1,3,10)
        past=torch.zeros_like(anchor[:,0]);out=[]
        for k in range(3):
            state=self.norm(h+self.lead.weight[k]+self.previous(past))
            past=anchor[:,k]+torch.bmm(state[:,None],w)[:,0]+b;out.append(past)
        return torch.stack(out,dim=1)

def description(source,name):
    """Public task/object descriptors, available before the trial. No phase or inferred contact."""
    n=name.lower()
    grasp=float(source=='brml' or source=='handdata' or n in ('cyl','sph','trid','reacyl','reasph','pour','screw','eatfruit'))
    sphere=float(any(s in n for s in ('ball','ellipsoid','sphere','sph')))
    cylinder=float(any(s in n for s in ('bottle','cyl','pour','screw')))
    softness=1. if n in ('soft ellipsoid','tennis ball') else -1. if n in ('rigid ellipsoid','full bottle','half-full bottle') or 'metal' in n or 'wood' in n else 0.
    fill=1. if n=='full bottle' else .5 if n=='half-full bottle' else 0.
    return [1.,grasp,sphere,cylinder,softness,fill,float('metal' in n),float('wood' in n),float('tripod' in n or n=='trid'),float('box' in n or 'wall' in n)]

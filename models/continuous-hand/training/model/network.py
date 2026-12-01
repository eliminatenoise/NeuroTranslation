"""One timed-history attention network for future bend and force changes."""
from pathlib import Path
import sys
import torch
from torch import nn
from safetensors.torch import load_file
from records import H,INPUT_SIZE
PRIOR=H
from cue_network import TemporalBlock

class HistoryNet(nn.Module):
    def __init__(self,initial=None,autoregressive=False):
        super().__init__()
        self.input=nn.Linear(INPUT_SIZE,48)
        self.position=nn.Parameter(torch.zeros(8,48))
        self.task=nn.Embedding(2,48)
        self.blocks=nn.ModuleList([TemporalBlock(48),TemporalBlock(48)])
        self.norm=nn.LayerNorm(48);self.autoregressive=autoregressive
        if autoregressive:
            self.lead=nn.Embedding(3,48)
            self.previous=nn.Linear(18,48,bias=False)
            self.next=nn.Linear(48,18)
            nn.init.zeros_(self.next.weight);nn.init.zeros_(self.next.bias)
        else:
            self.output=nn.Linear(48,54);nn.init.zeros_(self.output.weight);nn.init.zeros_(self.output.bias)
        if initial is not None:
            prior=load_file(str(initial))
            with torch.no_grad():self.position.copy_(prior['position'])
            for i,b in enumerate(self.blocks):
                prefix=f'blocks.{i}.';b.load_state_dict({k[len(prefix):]:v for k,v in prior.items() if k.startswith(prefix)})
            self.norm.load_state_dict({k[5:]:v for k,v in prior.items() if k.startswith('norm.')})
    def tokens(self,x,task):
        return self.input(x)+self.position+self.task(task)[:,None]
    def encode(self,x,task,passes):
        z=self.tokens(x,task)
        for _ in range(passes):
            for block in self.blocks:z=block(z)
        return self.norm(z[:,-1]+.25*z.mean(1))
    def forward(self,x,task,passes,anchor):
        h=self.encode(x,task,passes)
        if not self.autoregressive:return anchor+12*self.output(h).reshape(-1,3,18)
        earlier=torch.zeros((len(h),18),device=h.device,dtype=h.dtype);out=[]
        for lead in range(3):
            q=self.norm(h+self.lead.weight[lead]+self.previous(earlier/12))
            earlier=anchor[:,lead]+12*self.next(q)
            out.append(earlier)
        return torch.stack(out,dim=1)

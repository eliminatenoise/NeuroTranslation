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

class CueNet(nn.Module):
    def __init__(self,channels,inherit=None):
        super().__init__()
        self.input=nn.Linear(channels*10,48)
        self.position=nn.Parameter(torch.zeros(10,48));self.task=nn.Embedding(4,48)
        self.blocks=nn.ModuleList([TemporalBlock(48),TemporalBlock(48)])
        self.norm=nn.LayerNorm(48);self.output=nn.Linear(48,4);self.dropout=nn.Dropout(.18)
        if inherit:
            init=load_file(str(inherit))
            with torch.no_grad():
                self.position[:8].copy_(init['position']);self.position[8:].copy_(init['position'][-2:])
            for i,b in enumerate(self.blocks):
                pre=f'blocks.{i}.';b.load_state_dict({k[len(pre):]:v for k,v in init.items() if k.startswith(pre)})
            self.norm.load_state_dict({k[5:]:v for k,v in init.items() if k.startswith('norm.')})
    def forward(self,x,kind):
        z=self.input(x)+self.position[:x.shape[1]]+self.task(kind)[:,None]
        for _ in range(2):
            for block in self.blocks:z=block(z)
        pooled=self.norm(z[:,4:].mean(1))
        return self.output(self.dropout(pooled)).gather(1,kind[:,None]).squeeze(1)

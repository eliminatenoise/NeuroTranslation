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


class MotorTransformer(nn.Module):
    """Four recording systems plus an independent HVC archive with local spike clusters."""
    def __init__(self,width=48,rank=8):
        super().__init__()
        self.neural=nn.Parameter(torch.randn(5,128,width)/math.sqrt(128))
        self.body=nn.Parameter(torch.randn(5,44,width)/math.sqrt(44))
        self.vocal_population=nn.Linear(12,width,bias=False)
        self.vocal_sound=nn.Linear(8,width,bias=False)
        self.domain=nn.Embedding(5,width);self.mode=nn.Embedding(3,width)
        self.times=nn.Parameter(torch.randn(8,width)*.025)
        self.blocks=nn.ModuleList([TemporalBlock(width),TemporalBlock(width)])
        self.down=nn.Parameter(torch.randn(2,5,width,rank)/math.sqrt(width))
        self.up=nn.Parameter(torch.zeros(2,5,rank,width))
        self.norm=nn.LayerNorm(width)
        self.readout=nn.Parameter(torch.zeros(5,width,93));self.bias=nn.Parameter(torch.zeros(5,93))
        self.vocal_readout=nn.Linear(width,8,bias=False);nn.init.zeros_(self.vocal_readout.weight)
        with torch.no_grad():self.body[3:].zero_()

    def initialize_grasp(self,weights):
        with torch.no_grad():
            self.neural[:3].copy_(weights['neural']);self.body[:3].copy_(weights['body'])
            self.domain.weight[:3].copy_(weights['domain.weight']);self.mode.weight.copy_(weights['mode.weight'])
            self.times.copy_(weights['times'])
            for i,block in enumerate(self.blocks):
                prefix=f'blocks.{i}.';block.load_state_dict({k[len(prefix):]:v for k,v in weights.items() if k.startswith(prefix)})
            self.norm.load_state_dict({k[5:]:v for k,v in weights.items() if k.startswith('norm.')})
            self.readout[:3,:,:86].copy_(weights['readout']);self.bias[:3,:86].copy_(weights['bias'])

    def project(self,d,n,b,pop,mode):
        electrical=n@self.neural[d,:n.shape[-1]]
        effector=b@self.body[d,:b.shape[-1]]
        if d>=3:
            electrical=electrical+self.vocal_population(pop)
            effector=effector+self.vocal_sound(b)
        x=electrical*(mode!=1)[:,None,None]+effector*(mode!=0)[:,None,None]
        return x+self.domain.weight[d]+self.mode(mode)[:,None,:]+self.times

    def encode(self,group_inputs):
        inputs=[];codes=[]
        for domain,n,b,pop,mode,_ in group_inputs:
            x=self.project(domain,n,b,pop,mode);inputs.append(x);codes.append(torch.full_like(mode,domain))
        x=torch.cat(inputs);d=torch.cat(codes)
        for i,block in enumerate(self.blocks):
            x=block(x)
            adjustment=torch.bmm(F.gelu(torch.bmm(x,self.down[i,d])),self.up[i,d])
            x=x+adjustment
        return self.norm(x[:,-1]).split([len(v) for v in inputs])

    def forward(self,group_inputs,features=False):
        states=self.encode(group_inputs);out=[]
        for z,(d,_n,_b,_p,_m,anchor) in zip(states,group_inputs):
            width=anchor.shape[-1]
            delta=z@self.readout[d,:,:width]+self.bias[d,:width]
            if d>=3:delta=torch.cat((delta[:,:8]+self.vocal_readout(z),delta[:,8:]),dim=-1)
            out.append(anchor+delta)
        return (out,states) if features else out

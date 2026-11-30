"""Recurrent attention estimates a pressure event, total force and the distribution across a pad."""
import torch
from torch import nn
from torch.nn import functional as F

class TemporalBlock(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.norm1=nn.LayerNorm(width)
        self.qkv=nn.Linear(width,width*3)
        self.proj=nn.Linear(width,width)
        self.norm2=nn.LayerNorm(width)
        self.ff=nn.Sequential(nn.Linear(width,width*2),nn.GELU(),nn.Linear(width*2,width))
    def forward(self,x):
        b,t,w=x.shape
        q,k,v=self.qkv(self.norm1(x)).reshape(b,t,3,4,w//4).permute(2,0,3,1,4).unbind(0)
        x=x+self.proj(F.scaled_dot_product_attention(q,k,v).transpose(1,2).reshape(b,t,w))
        return x+self.ff(self.norm2(x))

class PadNet(nn.Module):
    def __init__(self,width=48):
        super().__init__()
        self.visual=nn.Linear(47,width)
        self.pressure=nn.Linear(1,width)
        self.available=nn.Embedding(3,width)
        self.positions=nn.Parameter(torch.randn(4,width)*.02)
        self.places=nn.Parameter(torch.randn(40,width)*.02)
        self.blocks=nn.ModuleList([TemporalBlock(width),TemporalBlock(width)])
        self.norm=nn.LayerNorm(width)
        self.scene=nn.Linear(width*2+1,width)
        self.field=nn.Sequential(nn.Conv2d(width,width,3,padding=1),nn.GELU(),nn.Conv2d(width,width,1))
        self.horizons=nn.Embedding(3,width)
        self.last_prediction=nn.Linear(2,width)
        self.scalar=nn.Linear(width,2)
        self.local=nn.Linear(width,1)
    def forward(self,image,loads,mode,passes):
        loads=torch.nan_to_num(loads,nan=0.).clamp_min(0)
        has_image=(mode!=1)[:,None,None,None]
        has_pad=(mode!=0)[:,None,None,None]
        visual=self.visual(image)*has_image
        pressure=self.pressure(torch.log1p(loads)[...,None])*has_pad
        region=visual+pressure+self.places[None,None]+self.available(mode)[:,None,None]
        history=region.mean(2)+self.positions[None]
        for _ in range(passes):
            for block in self.blocks:history=block(history)
        last_load=torch.log1p(loads[:,-1].sum(-1,keepdim=True))*(mode!=0)[:,None]
        scene=self.norm(self.scene(torch.cat([history[:,-1],history.mean(1),last_load],dim=-1)))
        local=region[:,-1]+.25*(region[:,-1]-region[:,0])
        field=local.transpose(1,2).reshape(len(image),-1,5,8)
        local=local+self.field(field).flatten(2).transpose(1,2)
        previous=torch.zeros((len(image),2),device=image.device,dtype=image.dtype)
        logits=[];log_force=[];distribution=[]
        for i in range(3):
            context=self.norm(scene+self.horizons.weight[i]+self.last_prediction(previous))
            event,change=self.scalar(context).unbind(-1)
            logtotal=F.softplus(change+last_load[:,0])
            place=self.local(torch.tanh(local+context[:,None])).squeeze(-1)
            previous=torch.stack([event.sigmoid(),logtotal],dim=-1)
            logits.append(event);log_force.append(logtotal);distribution.append(place)
        return torch.stack(logits,1),torch.stack(log_force,1),torch.stack(distribution,1)
def values(output):
    event,log_force,places=output
    total=torch.expm1(log_force.clamp_max(12))
    return torch.cat([event.sigmoid()[...,None],total[...,None],F.softmax(places,dim=-1)*total[...,None]],dim=-1)
def objective(output,target,mode):
    event,predicted,places=output
    finite=target.isfinite().all(-1);finite[:,0]&=mode==0
    grid=torch.nan_to_num(target,nan=0.).clamp_min(0);force=grid.sum(-1)
    label=(force>=1).to(force.dtype)
    region=grid/force.clamp_min(.0001)[...,None]
    centre=-(region*F.log_softmax(places,dim=-1)).sum(-1)
    loss=(F.binary_cross_entropy_with_logits(event,label,reduction='none')
          +.7*F.smooth_l1_loss(predicted,torch.log1p(force),reduction='none')+.13*label*centre)
    weights=finite*torch.tensor([.18,.64,.18],dtype=force.dtype,device=force.device)
    return (loss*weights).sum()/weights.sum().clamp_min(1)

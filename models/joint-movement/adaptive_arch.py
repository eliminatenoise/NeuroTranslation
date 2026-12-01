"""Mix recent measurements, linear forecasts and one shared transformer using available inputs."""
import torch
from torch import nn
from joint_arch import MotorTransformer

COMPONENTS=('mean','last','stationary_wrist','linear_neural','linear_body','linear_combined',
            'shared_neural','shared_body','shared_combined')

class AdaptiveMotor(nn.Module):
    def __init__(self):
        super().__init__();self.core=MotorTransformer()
        self.gate=nn.Linear(48,len(COMPONENTS),bias=False);nn.init.zeros_(self.gate.weight)
        self.preference=nn.Parameter(torch.zeros(5,3,93,len(COMPONENTS)))

    def candidates(self,rows):
        groups=[]
        for d,n,b,p,anchor,_physical,_present,_zero in rows:
            for m in range(3):
                mode=torch.full((len(n),),m,dtype=torch.long,device=n.device)
                groups.append((d,n,b,p,mode,anchor[m]))
        predictions,states=self.core(groups,features=True)
        values=[]
        for i,(d,n,b,p,anchor,physical,present,zero) in enumerate(rows):
            ps=predictions[3*i:3*i+3];z=torch.stack(states[3*i:3*i+3])
            options=torch.stack((torch.zeros_like(physical),physical,zero,*anchor.unbind(0),*ps),dim=-1)
            values.append((options,z,present))
        return values

    def availability(self,d,mode,present):
        batch,width=present.shape
        available=torch.ones((batch,width,9),dtype=torch.bool,device=present.device)
        neural=torch.zeros(width,dtype=torch.bool,device=present.device)
        if d in (0,1):neural[22:]=True
        if d>=3:neural[8:]=True
        available[:,:,1]=present & (((mode!=1)[:,None]&neural) | ((mode!=0)[:,None]&~neural))
        available[:,:,2]=False
        if d==2:available[:,19:22,2]=(mode!=0)[:,None]
        for j in range(3):
            allow=(mode==j)|(mode==2)
            available[:,:,3+j]=allow[:,None];available[:,:,6+j]=allow[:,None]
        return available

    def blend(self,d,mode,components):
        options,z,present=components;row=torch.arange(len(mode),device=mode.device);hidden=z[mode,row]
        logits=self.preference[d,mode,:options.shape[1]]+self.gate(hidden)[:,None,:]
        available=self.availability(d,mode,present)
        gates=torch.softmax(logits.masked_fill(~available,-torch.inf),dim=-1)
        return (options*gates).sum(-1),hidden,gates

    def forward(self,rows,modes):
        pool=self.candidates(rows)
        return [self.blend(row[0],m,c) for row,m,c in zip(rows,modes,pool)]

"""Use strictly earlier neural population measurements to condition the public full recurrent model."""
import math
import torch
from torch import nn
from torch.nn import functional as F
class EpisodeIngress(nn.Module):
    def __init__(self):
        super().__init__();self.projection=nn.Linear(195,2304,bias=False)
    def forward(self,base,features,elapsed,present,passes):
        if features.ndim!=2 or not present.any():raise ValueError('A real earlier trial is required')
        x=features[present][None];dt=elapsed[present][None]
        evidence=self.projection(x);age=torch.log1p((-dt).clamp_min(0)/.02).unsqueeze(-1)
        history=evidence+base.time_projection(age);query=base.query.expand(1,-1,-1)
        embeddings=torch.cat((history,query),1);ev=torch.cat((evidence,torch.zeros_like(query)),1)
        obs=torch.ones((1,len(x[0])+1),dtype=torch.bool,device=x.device);obs[:,-1]=False
        v=base.backbone(embeddings,ev,obs,passes=passes).last_hidden_state[:,-1].float()
        if not torch.isfinite(v).all():raise ValueError('Nonfinite recurrent state')
        return v
class ContextCorrection(nn.Module):
    def __init__(self,context_width):
        super().__init__();self.projection=nn.Linear(context_width,48,bias=False)
        self.output=nn.Parameter(torch.zeros(3,48,86));self.bias=nn.Parameter(torch.zeros(3,86))
    def forward(self,state,local,domain):
        feature=torch.tanh(self.projection(F.layer_norm(state,(state.shape[-1],))))
        change=feature*(1+torch.tanh(local))
        return torch.bmm(change.unsqueeze(1),self.output[domain]).squeeze(1)+self.bias[domain]

"""Present source-aligned past electrical and effector measurements to one full research backbone."""
import torch
from torch import nn
from torch.nn import functional as F

class NativeObservation(nn.Module):
    def __init__(self):
        super().__init__()
        self.legacy=nn.Linear(195,2304,bias=False)
        self.neural=nn.Linear(256,96,bias=False);self.body=nn.Linear(88,96,bias=False)
        self.population=nn.Linear(24,96,bias=False);self.domain=nn.Embedding(5,96);self.mode=nn.Embedding(3,96);self.kind=nn.Embedding(3,96)
        self.output=nn.Linear(96,2304,bias=False)

    def encode(self,t,ids,modes):
        d=t['domain'][ids];elect=(modes!=1)[:,None,None];motor=(modes!=0)[:,None,None]
        es=elect&t['n_seen'][ids,:,None];bs=motor&t['b_seen'][ids,:,None]
        measured=es|bs
        x=(self.neural(t['n'][ids])+self.population(t['pop'][ids]))*es+self.body(t['b'][ids])*bs
        x=x+self.domain(d)[:,None]+self.mode(modes)[:,None]+self.kind(t['kind'][ids])
        evidence=self.legacy(t['legacy'][ids])*es+self.output(torch.tanh(x))
        return evidence,t['dt'][ids],measured.squeeze(-1)

    def forward(self,base,t,ids,modes,passes):
        evidence,dt,visible=self.encode(t,ids,modes)
        # Each item is evaluated only beside histories with the same number of actual measurements.
        lengths=visible.sum(1)
        if (lengths!=lengths[0]).any() or lengths[0]==0:raise ValueError('Use a group with equal positive token counts.')
        batch,len_=len(ids),int(lengths[0])
        ev=evidence[visible].reshape(batch,len_,2304);times=dt[visible].reshape(batch,len_)
        age=torch.log1p((-times).clamp_min(0)/.02).unsqueeze(-1);x=ev+base.time_projection(age)
        query=base.query.expand(batch,-1,-1);h=torch.cat((x,query),1);e=torch.cat((ev,torch.zeros_like(query)),1)
        observed=torch.ones((batch,len_+1),dtype=torch.bool,device=ids.device);observed[:,-1]=False
        result=base.backbone(h,e,observed,passes=passes).last_hidden_state[:,-1].float()
        if not torch.isfinite(result).all():raise ValueError('Nonfinite native representation.')
        return result

class NativeCorrection(nn.Module):
    def __init__(self,width):
        super().__init__();self.project=nn.Linear(width,48,bias=False)
        self.coefficients=nn.Parameter(torch.zeros(5,3,48,93));self.bias=nn.Parameter(torch.zeros(5,3,93))

    def forward(self,state,near,domain,mode,width):
        context=torch.tanh(self.project(F.layer_norm(state,(state.shape[-1],))))
        x=context*(1+torch.tanh(near))
        return torch.bmm(x[:,None],self.coefficients[domain,mode,:,:width]).squeeze(1)+self.bias[domain,mode,:width]

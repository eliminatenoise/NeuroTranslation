"""Temporal attention for archived knee movement."""
import torch
from torch import nn
from torch.nn import functional as F
CHANNELS=64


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

class KneeForecast(nn.Module):
    def __init__(self):
        super().__init__()
        self.input = nn.Linear(CHANNELS, 48)
        self.position = nn.Parameter(torch.randn(8, 48) * .02)
        self.blocks = nn.ModuleList([TemporalBlock(48), TemporalBlock(48)])
        self.norm = nn.LayerNorm(48)
        self.mix = nn.Linear(48, 4)
        self.residual = nn.Linear(48, 1)
        nn.init.zeros_(self.mix.weight)
        nn.init.zeros_(self.residual.weight)
        nn.init.zeros_(self.residual.bias)
        with torch.no_grad():
            self.mix.bias.copy_(torch.tensor([0., -3., -1., 3.]))

    def representation(self, tokens):
        z = self.input(tokens) + self.position
        for layer in self.blocks:
            z = layer(z)
        return self.norm(z[:, -1])

    def forward(self, tokens, physical):
        z = self.representation(tokens)
        weights = self.mix(z).softmax(-1)
        return (physical * weights).sum(-1) + 45 * torch.tanh(self.residual(z).squeeze(-1))

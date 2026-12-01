"""Forecast finger bends using explicit per-joint observation flags."""
from pathlib import Path
import sys
import numpy as np
import torch
from torch import nn
from safetensors.torch import load_file

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
sys.path.insert(0, str(PARENT))
from finger_model import FingerModel

METHODS = ("last", "joint_linear", "cross_joint_linear", "masked_attention")

def tensor_history(values, device="cpu"):
    q = np.asarray(values, dtype=np.float32)
    if q.shape[-2:] != (8, 15) or q.ndim not in (2, 3):
        raise ValueError("Supply eight observations of fifteen finger bends. Use null for a missing joint.")
    if np.isinf(q).any() or ((q[np.isfinite(q)] < 0) | (q[np.isfinite(q)] > 180)).any():
        raise ValueError("Observed bends must be finite and between zero and 180 degrees.")
    if q.ndim == 2:
        q = q[None]
    valid = np.isfinite(q)
    if not valid.any(axis=2).all():
        raise ValueError("Every row needs at least one visible bend. Start a new history after the whole hand disappears.")
    return torch.tensor(np.where(valid,q,0), device=device), torch.tensor(valid, device=device)

def causal_fill(q, valid, prior):
    time = torch.arange(1, q.shape[1]+1, device=q.device)[None,:,None]
    last = torch.where(valid, time, 0).cummax(dim=1).values
    values = torch.cat((prior[None,None,:].expand(len(q),1,-1), torch.where(valid,q,0)), dim=1)
    return torch.gather(values, 1, last)

def linear_features(filled, valid, prior):
    """One set of features per joint. All values are available at forecast time."""
    recent = ((filled[:, -1] - prior) / 45).clamp(-4, 4)
    steps = ((filled[:,1:] - filled[:,:-1]) / 25).clamp(-4, 4).transpose(1, 2)
    return torch.cat((recent[:,:,None], steps, valid.transpose(1,2).to(filled.dtype)), dim=2)

class MaskedFingerModel(nn.Module):
    def __init__(self, base, loops):
        super().__init__()
        self.core = FingerModel(base["prior"], loops=loops)
        self.core.load_state_dict(base)
        width = self.core.ingress.out_features
        self.missing_input = nn.Linear(15, width, bias=False)
        nn.init.zeros_(self.missing_input.weight)

    def forward(self, q, valid):
        filled = causal_fill(q, valid, self.core.prior[:15])
        camera = valid.any(dim=2, keepdim=True).to(q.dtype)
        joint_delta = ((filled[:,1:] - filled[:,:-1])/25).clamp(-4,4)
        joint_delta = joint_delta * (valid[:,1:] & valid[:,:-1])
        delta = torch.cat((torch.zeros_like(q[:,:1]), joint_delta), dim=1)
        unused = q.new_zeros(len(q), 8, 28)
        flags = torch.cat((camera, torch.zeros_like(camera).expand(-1,-1,2)), dim=2)
        features = torch.cat(((filled-90)/90*camera, delta, unused, flags), dim=2)
        z = self.core.ingress(features) + self.core.times + self.missing_input((~valid).to(q.dtype))
        for _ in range(self.core.loops):
            for block in self.core.blocks:
                z = block(z)
        residual = self.core.head(self.core.norm(z[:,-1]))[:,:15]
        return (filled[:,-1] + residual*self.core.scale[:15]).clamp(0,180)

def initialize(loops):
    return MaskedFingerModel(load_file(str(PARENT/"attention.safetensors"),device="cpu"), loops)

def linear_predictions(filled, features, joint, cross):
    batch = len(features)
    single = (features * joint[:,1:]).sum(dim=2) + joint[:,0]
    combined = features.reshape(batch,-1) @ cross[1:] + cross[0]
    anchor = filled[:,-1]
    return (anchor+25*single).clamp(0,180), (anchor+25*combined).clamp(0,180)

def predictions(model, q, valid, coefficients):
    prior = model.core.prior[:15]
    filled = causal_fill(q,valid,prior)
    features = linear_features(filled,valid,prior)
    single,cross = linear_predictions(filled,features,*coefficients)
    return torch.stack((filled[:,-1], single, cross, model(q,valid)),dim=1)

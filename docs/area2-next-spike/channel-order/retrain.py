"""Refit the released compact models using the published Han training-file asset.

Usage: python retrain.py recording.nwb new-output-directory
Dependencies: Python 3.13, h5py, NumPy, PyTorch (CPU).
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from recording import EXPECTED, Recording

N = 49
STEPS = (0, 128, 384, 768, 1536)

def trial_weights(trials):
    _,inv,n=np.unique(trials,return_inverse=True,return_counts=True)
    w=1./n[inv]
    return w/w.sum()
def moments(a):
    w=trial_weights(a["trial"])[:,None,None]*a["present"][:,:,49:54]
    y=a["values"][:,:,49:54].astype("f8")
    mean=(w*y).sum(axis=(0,1))/w.sum(axis=(0,1))
    scale=np.sqrt((w*(y-mean)**2).sum(axis=(0,1))/w.sum(axis=(0,1)))
    return mean,scale.clip(1e-6)
def prep(a,normal):
    counts=a["values"][:,:,:49]
    neural=np.concatenate([np.log1p(counts).transpose(0,2,1),np.eye(9,dtype="f4")[a["age_bin"]]],axis=2)
    mask=a["present"][:,:,49:54]
    body=np.where(mask,(a["values"][:,:,49:54]-normal[0])/normal[1],0.)
    return torch.from_numpy(neural.copy()),torch.from_numpy(np.concatenate([body,mask],axis=2).reshape(len(body),-1).astype("f4"))

class Tokens(nn.Module):
    def __init__(self):
        super().__init__()
        self.history=nn.Linear(17,16)
        self.identities=nn.Embedding(N,16)
        self.body=nn.Linear(80,16)
        self.norm=nn.LayerNorm(16)
        self.attn=nn.MultiheadAttention(16,4,batch_first=True)
        self.ff=nn.Sequential(nn.LayerNorm(16),nn.Linear(16,32),nn.GELU(),nn.Linear(32,16))
        self.score=nn.Linear(16,1)
        self.quiet=nn.Linear(16,1)
    def forward(self,x,b,arm,identity):
        z=self.history(x)
        if arm.startswith("named"):z=z+self.identities(identity)[None,:,:]
        if arm.endswith("body"):z=z+self.body(b)[:,None,:]
        q=self.norm(z)
        z=z+self.attn(q,q,q,need_weights=False)[0]
        z=z+self.ff(z)
        return torch.cat([self.score(z).squeeze(-1),self.quiet(z.mean(1))],1)
def targets(a,y):
    for k in ("issue_ms","trial"): np.testing.assert_array_equal(a[k],y[k])
    mask=y["event"];assert mask.shape==(len(a["trial"]),50) and mask.any(1).all()
    return torch.from_numpy(mask)
@torch.inference_mode()
def predict(net,x,b,arm,ids):
    net.eval()
    with torch.backends.mha_fastpath_disabled() if hasattr(torch.backends,"mha_fastpath_disabled") else __import__("contextlib").nullcontext():
        parts=[net(t,v,arm,ids).double().softmax(1).numpy() for t,v in zip(x.split(128),b.split(128),strict=True)]
    return np.concatenate(parts)
def nll(p,y,tr):
    values=-np.log(np.maximum((p*y).sum(1),1e-300))
    return float(values@trial_weights(tr))

def refit(recording_path, output):
    import h5py
    with recording_path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != EXPECTED:
        raise ValueError("Use the specified Han training-file asset from the DANDI release.")
    output.mkdir(parents=True, exist_ok=False)
    with h5py.File(recording_path, "r") as source:
        recording = Recording(source)
        fit, train_events = recording.make("fit")
        config, config_events = recording.make("config")
    assert len(fit["trial"]) == 10901 and len(config["trial"]) == 3571
    labels = targets(fit, train_events)
    config_labels = targets(config, config_events).numpy()
    normalization = moments(fit)
    x, b = prep(fit, normalization)
    vx, vb = prep(config, normalization)
    weights = trial_weights(fit["trial"])
    order = torch.arange(N)
    summary = {}
    for arm in ("shared_neural", "shared_body", "named_neural", "named_body"):
        for seed in (9217, 9218):
            torch.manual_seed(seed)
            rng = np.random.default_rng(seed + 1)
            model = Tokens()
            optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
            best = float("inf")
            checks = {}
            run = f"{arm}-{seed}"
            for step in range(STEPS[-1] + 1):
                if step in STEPS:
                    forecast = predict(model, vx, vb, arm, order)
                    loss = nll(forecast, config_labels, config["trial"])
                    checks[step] = loss
                    if loss < best:
                        best, selected = loss, step
                        torch.save(model.state_dict(), output / (run + ".pt"))
                if step == STEPS[-1]:
                    break
                model.train()
                batch = torch.from_numpy(rng.choice(len(x), 32, p=weights))
                log_prob = model(x[batch], b[batch], arm, order).log_softmax(1)
                criterion = -log_prob.masked_fill(~labels[batch], -torch.inf).logsumexp(1).mean()
                optimizer.zero_grad(set_to_none=True)
                criterion.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.)
                optimizer.step()
            summary[run] = {"configuration_loss": checks, "selected_update": selected}
    (output / "configuration.json").write_text(json.dumps(summary, indent=2)+"\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    refit(args.recording, args.output)

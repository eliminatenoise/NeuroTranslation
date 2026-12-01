"""Refit the published compact or linear model on the two downloadable splits."""
import argparse
from copy import deepcopy
from hashlib import file_digest
import json
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import save_file
from forecast_model import GripForecast,Recordings,MODES,make_priors,objective
from packets import open_packets

MODE_IDS={n:i for i,n in enumerate(MODES)}
SEED=2026112953

def sampled(dataset, number, rng, subset):
    w = dataset.weights.copy()
    if subset == "box":
        w[dataset.key[:, 0] != 0] = 0
        w /= w.sum()
    trial = rng.choice(len(w), size=number, p=w)
    domain = dataset.key[trial, 0]
    mode = np.empty(number, dtype=int)
    for d, names in ((0, ("eyes", "scalp", "muscle", "scalp-muscle")),
                     (1, ("scalp", "muscle", "scalp-muscle", "movement", "muscle-movement", "all"))):
        selected = domain == d
        mode[selected] = rng.choice([MODE_IDS[n] for n in names], selected.sum())
    issue = rng.integers(25, size=number)
    return tuple(torch.as_tensor(a, dtype=torch.long, device=dataset.device) for a in (trial, issue, mode))


def loss(model, dataset, indices):
    trial, issue, mode = indices
    v, domain = dataset.features(trial, issue)
    return objective(model(v, domain, issue, mode), dataset.targets(trial, issue))


def fixed_validation(dataset, subset):
    rng = np.random.default_rng(SEED + 331)
    return [sampled(dataset, 192, rng, subset) for _ in range(12)]


@torch.inference_mode()
def validation(model, dataset, batches):
    return float(torch.stack([loss(model, dataset, batch) for batch in batches]).mean().item())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--family",choices=["transfer","fresh","linear"],default="transfer")
    parser.add_argument("--subset",choices=["box","pooled"],default="pooled")
    parser.add_argument("--threads",type=int,default=8)
    a=parser.parse_args()
    record=a.out.with_suffix(a.out.suffix+".json")
    if a.out.exists() or record.exists():raise FileExistsError(a.out)
    torch.manual_seed(SEED);torch.set_num_threads(a.threads);torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    raw=open_packets(a.packets,"fit")
    use=raw if a.subset=="pooled" else {k:v[raw["key"][:,0]==0] for k,v in raw.items()}
    fit=Recordings(raw,"cpu");dev=Recordings(open_packets(a.packets,"development"),"cpu")
    batches=fixed_validation(dev,a.subset)
    model=GripForecast(fit.sizes,make_priors(use),a.family)
    linear=a.family=="linear"
    optimizer=torch.optim.AdamW(model.parameters(),lr=.0007 if linear else .0015,weight_decay=.1 if linear else .025)
    rng=np.random.default_rng(SEED)
    best=validation(model,dev,batches);best_step=0;state=deepcopy(model.state_dict())
    for step in range(1,2401):
        indices=sampled(fit,192,rng,a.subset)
        optimizer.zero_grad(set_to_none=True);v=loss(model,fit,indices);v.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),2.);optimizer.step()
        if step%80==0:
            score=validation(model,dev,batches)
            if score<best-.001:best,best_step,state=score,step,deepcopy(model.state_dict())
            if step-best_step>=400:break
    a.out.parent.mkdir(parents=True,exist_ok=True)
    save_file({k:t.detach().cpu().contiguous() for k,t in state.items()},str(a.out))
    with a.out.open("rb") as f:digest=file_digest(f,"sha256").hexdigest()
    record.write_text(json.dumps({"family":a.family,"subset":a.subset,"steps":step,"selected_step":best_step,"sha256":digest},indent=2)+"\n")
    print("Selected step",best_step,"development loss",best,"weights",a.out)

if __name__=="__main__":main()

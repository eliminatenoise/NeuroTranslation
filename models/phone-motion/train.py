"""Fit the compact camera model on person-disjoint fitting and validation arrays."""

import argparse
import json
from pathlib import Path

import numpy as np
from safetensors.torch import load_file, save_file
import torch
from torch.nn import functional as F

from model_arch import KneeForecast

HERE = Path(__file__).resolve().parent


def read_split(path):
    with np.load(path, allow_pickle=False) as f:
        t, b, y, ids = (f[k] for k in ("tokens", "physical", "target_mm", "ids"))
    if t.ndim != 3 or t.shape[1:] != (8, 64) or b.shape != (len(t), 4) or y.shape != (len(t),) or ids.shape != (len(t), 5):
        raise ValueError("The prepared training arrays have incompatible shapes.")
    ok = np.isfinite(y)
    if not ok.any() or not np.isfinite(t).all() or not np.isfinite(b).all():
        raise ValueError("The input has missing features or no measured outcomes.")
    t, b, y, ids = t[ok], b[ok], y[ok], ids[ok]
    mass = np.ones(len(y), dtype=float)
    for level in range(1, 5):
        keys, inv = np.unique(ids[:, :level], axis=0, return_inverse=True)
        parents, ip, counts = np.unique(keys[:, :-1], axis=0, return_inverse=True, return_counts=True) if level > 1 else (None, np.zeros(len(keys), int), np.array([len(keys)]))
        mass /= counts[ip.reshape(-1)][inv.reshape(-1)]
    key, group, counts = np.unique(ids[:, :4], axis=0, return_inverse=True, return_counts=True)
    mass /= counts[group.reshape(-1)]
    np.testing.assert_allclose(mass.sum(), 1)
    return *(torch.from_numpy(a.astype(np.float32)) for a in (t, b, y)), ids, mass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--steps", type=int, default=1800)
    parser.add_argument("--check-every", type=int, default=60)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--start", type=Path, default=HERE / "starting-camera.safetensors")
    args = parser.parse_args()
    if min(args.steps, args.threads, args.check_every) < 1:
        parser.error("Steps, threads and check interval must be positive.")
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    ft, fb, fy, fi, w = read_split(args.fit)
    vt, vb, vy, vi, vw = read_split(args.validation)
    if set(fi[:, 0]) & set(vi[:, 0]):
        raise ValueError("A participant appears in both fitting and validation.")
    args.out.mkdir(parents=True, exist_ok=False)
    model = KneeForecast()
    model.load_state_dict(load_file(str(args.start)))
    model.blocks.requires_grad_(False)
    model.norm.requires_grad_(False)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=.0006, weight_decay=.001, foreach=False)
    rng = np.random.default_rng(2026112913)
    best = anchor = float("inf")
    stale = best_step = 0
    history = []
    for step in range(args.steps + 1):
        if step:
            sample = rng.choice(len(w), size=128, replace=True, p=w)
            opt.zero_grad(set_to_none=True)
            pred = model(ft[sample], fb[sample])
            F.smooth_l1_loss(pred / 40, fy[sample] / 40, beta=.2).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1)
            opt.step()
        if step % args.check_every and step != args.steps:
            continue
        with torch.no_grad():
            pred = torch.cat([model(vt[i:i+512], vb[i:i+512]) for i in range(0, len(vw), 512)])
        error = float(np.average(np.abs(pred.numpy() - vy.numpy()), weights=vw))
        history.append([step, error])
        if error < best:
            best, best_step = error, step
            target = args.out / "camera.safetensors"
            tmp = target.with_suffix(".tmp")
            save_file({k:v.detach().contiguous() for k,v in model.state_dict().items()}, str(tmp))
            tmp.replace(target)
        if best < anchor * .998:
            anchor, stale = best, 0
        else:
            stale += 1
        if step >= 360 and stale >= 5:
            break
    result = {"fit_people": len(set(fi[:,0])), "validation_people": len(set(vi[:,0])),
              "best_step": best_step, "performed": step, "validation_mm": best, "history": history}
    (args.out / "FIT.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

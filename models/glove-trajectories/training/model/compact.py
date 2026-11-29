"""Fit on training participants. Select checkpoints and recurrent depth only on development."""
import argparse
import os
from pathlib import Path
from time import monotonic
import numpy as np
import torch
from torch.nn import functional as F
from safetensors.torch import save_file, load_file
from data import H, HERE, MODES, PIP, SEED, load, select, read, save, sha, checkpoint, fast_risk, block_weights
from trajectory_net import TrajectoryNet, PREVIOUS

AVAILABLE = np.asarray([[axis in mode for axis in 'CPE'] for mode in MODES], np.float32)
DEPTHS = (1, 2, 4)
PRETRAINED = PREVIOUS / "starting-attention.safetensors"


def measurements(d):
    pose, step = d['pose'], d['step']
    return np.concatenate((np.nan_to_num(pose / 30).clip(-8, 8), np.nan_to_num(step / 12).clip(-8, 8),
                           np.isfinite(pose).astype('f4'), d['energy']), axis=-1).astype('f4')


def tensors(d, known, labels=False):
    keys = d['key']
    cue = np.where(np.isin(keys[:, 4], known), keys[:, 4], 40)
    out = [torch.from_numpy(measurements(d)), torch.tensor(cue, dtype=torch.long),
           torch.tensor(keys[:, 5], dtype=torch.long)]
    if labels:
        out += [torch.from_numpy(d['y'])]
    return out


@torch.inference_mode()
def forecast(model, values, template, mode, depth):
    x, c, phase = values[:3]
    mode_index = MODES.index(mode)
    flag = torch.from_numpy(AVAILABLE[mode_index])
    all_rows = []
    for idx in torch.arange(len(c)).split(512):
        flags = flag[None].expand(len(idx), -1)
        baseline = template[c[idx] if 'C' in mode else torch.full_like(c[idx], 40), phase[idx]]
        all_rows.append((baseline + model(x[idx], c[idx], phase[idx], flags, depth)).numpy())
    return np.concatenate(all_rows)


def run(scope, init):
    folder = HERE / 'attention' / (scope + '-' + init)
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / 'FIT.json').exists():
        raise RuntimeError('This completed fit already has a receipt.')
    plan = read(HERE / 'FIT-CHOICES.json')
    known = read(HERE / 'linear' / scope / 'FIT.json')['known']
    novel = read(HERE / 'UNSEEN-MOVEMENTS.json')
    fit, dev = load('fit'), load('development')
    if scope == 'unseen':
        fit = select(fit, np.isin(fit['key'][:, 4], known))
        dev = select(dev, np.isin(dev['key'][:, 4], novel['unseen_development']))
    train = tensors(fit, known, True)
    valid = tensors(dev, known)
    weights = block_weights(fit['key'])
    with np.load(HERE / 'linear' / scope / 'template.npz') as z:
        template = torch.from_numpy(z['values'])
    torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS', 3)))
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    model = TrajectoryNet(PRETRAINED if init == 'inherited' else None)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0009, weight_decay=.01)
    flags_bank = torch.from_numpy(AVAILABLE)
    horizon = torch.tensor([.15, .65, .20], dtype=torch.float32)
    joints = torch.full((12,), .20 / 12)
    joints[PIP] += .8 / 4
    xs, cues, phases, answers = train
    stamp = monotonic()
    # All methods see the same samples, modality availability and number of updates per epoch.
    best = {v: (float('inf'), 0) for v in DEPTHS}
    history, epoch = [], 0
    while True:
        epoch += 1
        model.train()
        for _ in range(plan['batches']):
            ix = torch.from_numpy(rng.choice(len(cues), size=plan['batch_size'], replace=True, p=weights))
            mode = torch.from_numpy(rng.choice(len(MODES), size=len(ix), p=[.40, .22, .12, .10, .10, .06]))
            flags = flags_bank[mode]
            cue = cues[ix]
            # Unknown instructions must have appeared in training even for the full model.
            hide = torch.from_numpy(rng.random(len(ix)) < .10)
            cue = torch.where(hide, 40, cue)
            used = torch.where(flags[:, 0].bool(), cue, 40)
            anchor = template[used, phases[ix]]
            depth = int(rng.choice(DEPTHS))
            predicted = anchor + model(xs[ix], cue, phases[ix], flags, depth)
            target = answers[ix]
            good = torch.isfinite(target)
            loss = F.smooth_l1_loss(predicted / 12, torch.nan_to_num(target) / 12, reduction='none', beta=.25)
            scale = horizon[None, :, None] * joints[None, None, :] * good
            loss = (loss * scale).sum() / scale.sum().clamp_min(1)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
            optimizer.step()
        model.eval()
        # Compare identical validation records, weighting the two deployment settings equally.
        row = {}
        for depth in DEPTHS:
            scores = [fast_risk(dev, forecast(model, valid, template, mode, depth)) for mode in ('CPE', 'CP')]
            value = float(np.mean(scores))
            row[str(depth)] = scores
            prev, _ = best[depth]
            if value < prev - plan['minimum_degree_improvement']:
                best[depth] = value, epoch
                path = folder / f'depth-{depth}.safetensors'
                tmp = path.with_suffix('.partial')
                save_file(model.state_dict(), str(tmp))
                tmp.replace(path)
        history.append(row)
        print(scope, init, epoch, {k:round(np.mean(v), 4) for k, v in row.items()}, flush=True)
        if epoch - max(e for _, e in best.values()) >= plan['patience_epochs']:
            break
    depth = min(DEPTHS, key=lambda k: (best[k][0], k))
    model.load_state_dict(load_file(str(folder / f'depth-{depth}.safetensors')))
    outputs = {m: forecast(model, valid, template, m, depth) for m in MODES}
    checkpoint(folder / 'development.npz', key=dev['key'], **outputs)
    save(folder / 'FIT.json', dict(scope=scope, initialization=init, initial_sha256=sha(PRETRAINED) if init=='inherited' else None,
                                    seed=SEED, steps_per_epoch=plan['batches'], epochs=epoch, depth=depth, results=best,
                                    fitting_people=np.unique(fit['key'][:,0]).tolist(), history=history,
                                    width=48, attention_heads=4, parameters=sum(v.numel() for v in model.parameters()),
                                    checkpoint=sha(folder / f'depth-{depth}.safetensors'), seconds=monotonic()-stamp))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('scope', choices=('all', 'unseen'))
    parser.add_argument('initial', choices=('fresh', 'inherited'))
    args = parser.parse_args()
    run(args.scope, args.initial)

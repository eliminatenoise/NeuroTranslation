"""Forecast hand events and muscle activity from the preceding 400 ms of a recording."""

from pathlib import Path
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from safetensors.torch import load_file

from joint_arch import TemporalBlock

MODES = {
    "eyes": (0, 1, 0, 0),
    "scalp": (1, 0, 0, 0),
    "muscle": (0, 0, 1, 0),
    "scalp-muscle": (1, 0, 1, 0),
    "movement": (0, 0, 0, 1),
    "muscle-movement": (0, 0, 1, 1),
    "all": (1, 0, 1, 1),
}
MOVEMENT_SCALE = np.array([50.] * 6 + [5.], np.float32)
PRETRAINED = Path(__file__).resolve().parent / "initial-attention.safetensors"
ISSUES = np.arange(25) * 100


def person_weights(key):
    """Equal laboratory weights, equal people per laboratory, equal trials per person."""
    groups, inverse, counts = np.unique(key[:, :2], axis=0, return_inverse=True, return_counts=True)
    domains, npeople = np.unique(groups[:, 0], return_counts=True)
    by_domain = dict(zip(domains, npeople))
    w = np.asarray([1 / (len(domains) * by_domain[d] * n) for (d, _), n in zip(groups, counts)])
    return w[inverse]


def make_priors(data):
    """Learn time-only forecasts from fitting people. Empty event bins borrow from adjacent times."""
    key = data["key"]
    hazard = np.zeros((2, 25, 4, 2), dtype=np.float32)
    prior_muscle = np.zeros((2, 25, 15), dtype=np.float32)
    prior_motion = np.zeros((2, 25, 7), dtype=np.float32)
    prior_task = np.full((2, 3), 1 / 3, dtype=np.float32)
    axis = ISSUES / 100
    kernel = np.exp(-0.5 * ((axis[:, None] - axis) / .85) ** 2)
    for d in np.unique(key[:, 0]):
        keep = key[:, 0] == d
        w = person_weights(key[keep])
        w *= len(w) / w.sum()
        tasks = data["task"][keep]
        if d == 0:
            hits = np.bincount(tasks, weights=w, minlength=3) + 1
            prior_task[d] = hits / hits.sum()
        for dest, values in ((prior_muscle, data["target_muscle"]), (prior_motion, data["target_motion"])):
            values = values[keep]
            mass = (np.isfinite(values) * w[:, None, None]).sum(0)
            total = (np.nan_to_num(values) * w[:, None, None]).sum(0)
            dest[d] = (kernel @ total) / np.maximum(kernel @ mass, 1e-8)
        event = data["event_ms"][keep, None, :]
        risk = event > ISSUES[None, :, None]
        hit = risk & (event <= ISSUES[None, :, None] + 200)
        for c in range(4):
            weight = w if c == 0 else w * (tasks == c - 1)
            hit_count = kernel @ (hit * weight[:, None, None]).sum(0)
            exposures = kernel @ (risk * weight[:, None, None]).sum(0)
            if c == 0:
                hazard[d, :, c] = (hit_count + .25) / (exposures + 1)
            else:
                hazard[d, :, c] = (hit_count + 12 * hazard[d, :, 0]) / (exposures + 12)
    return {
        "hazard": np.clip(hazard, .001, .999),
        "muscle": prior_muscle,
        "motion": prior_motion / MOVEMENT_SCALE,
        "task": prior_task,
    }


class Recordings:
    def __init__(self, data, device):
        self.device = device
        self.key = data["key"].copy()
        self.sizes = []
        signals = []
        for k in ("scalp", "eye", "muscle", "motion"):
            v = data[k]
            x = v.reshape(*v.shape[:2], -1)
            if not np.isfinite(x).all():
                raise ValueError(f"Nonfinite input in {k}")
            self.sizes.append(x.shape[-1])
            signals.append(x)
        self.x = torch.as_tensor(np.concatenate(signals, axis=-1), device=device)
        self.domain = torch.as_tensor(self.key[:, 0].copy(), dtype=torch.long, device=device)
        self.hist = torch.arange(8, device=device)
        self.weights = person_weights(self.key)
        self.labels = {}
        for k in ("event_ms", "task", "target_muscle", "target_motion"):
            if k in data:
                dtype = torch.long if k == "task" else torch.float32
                self.labels[k] = torch.as_tensor(data[k], dtype=dtype, device=device)
        if "target_motion" in self.labels:
            scale = torch.as_tensor(MOVEMENT_SCALE, device=device)
            self.labels["target_motion"] = self.labels["target_motion"] / scale

    def features(self, trial, issue, wrong=None):
        indices = issue[:, None] * 2 + self.hist
        v = self.x[trial[:, None], indices]
        if wrong is not None:
            n = self.sizes[0]
            v = torch.cat((self.x[wrong[:, None], indices, :n], v[:, :, n:]), dim=-1)
        return v, self.domain[trial]

    def targets(self, trial, issue):
        time = issue[:, None] * 100
        events = self.labels["event_ms"][trial]
        risk = events > time
        return (risk, (risk & (events <= time + 200)).float(), self.labels["task"][trial],
                self.labels["target_muscle"][trial, issue], self.labels["target_motion"][trial, issue])


def masked_mean(values, mask):
    return torch.where(mask, values, 0.).sum() / mask.sum().clamp_min(1)


class GripForecast(nn.Module):
    def __init__(self, sizes, priors, family):
        super().__init__()
        self.family = family
        self.sizes = sizes
        self.register_buffer("signal_mask", torch.tensor(list(MODES.values()), dtype=torch.float32))
        for name, a in priors.items():
            self.register_buffer("prior_" + name, torch.from_numpy(a))
        self.register_buffer("clock", torch.eye(25))
        n = sum(sizes)
        width = 48
        if family == "linear":
            # Two averages, the current reading and its change span the same 400 ms.
            self.linear = nn.Linear(4 * n + 25 + 2 + len(MODES), 33)
            nn.init.zeros_(self.linear.weight)
            nn.init.zeros_(self.linear.bias)
        else:
            self.ingress = nn.Linear(n, width, bias=False)
            self.domain = nn.Embedding(2, width)
            self.mode = nn.Embedding(len(MODES), width)
            self.issue = nn.Embedding(25, width)
            self.times = nn.Parameter(torch.randn(8, width) * .025)
            self.blocks = nn.ModuleList([TemporalBlock(width), TemporalBlock(width)])
            self.norm = nn.LayerNorm(width)
            self.head = nn.Linear(width, 33)
            nn.init.zeros_(self.head.weight)
            nn.init.zeros_(self.head.bias)
            if family == "transfer":
                prior = load_file(str(PRETRAINED))
                with torch.no_grad():
                    self.times.copy_(prior["times"])
                for i, module in enumerate(self.blocks):
                    prefix = f"blocks.{i}."
                    module.load_state_dict({k[len(prefix):]: v for k, v in prior.items() if k.startswith(prefix)})
                self.norm.load_state_dict({k[5:]: v for k, v in prior.items() if k.startswith("norm.")})

    def forward(self, v, domain, issue, mode):
        mask = self.signal_mask[mode]
        parts = v.split(self.sizes, dim=-1)
        visible = torch.cat([p * mask[:, i, None, None] for i, p in enumerate(parts)], dim=-1)
        if self.family == "linear":
            design = torch.cat((visible[:, -1], visible[:, :4].mean(1), visible[:, 4:].mean(1),
                                visible[:, -1] - visible[:, 0], self.clock[issue],
                                F.one_hot(domain, 2).float(), F.one_hot(mode, len(MODES)).float()), dim=-1)
            out = self.linear(design)
        else:
            x = self.ingress(visible) + self.times
            x = x + (self.domain(domain) + self.mode(mode) + self.issue(issue))[:, None]
            for block in self.blocks:
                x = block(x)
            out = self.head(self.norm(x[:, -1]))
        hazard = torch.logit(self.prior_hazard[domain, issue]) + out[:, :8].reshape(-1, 4, 2)
        task = torch.log(self.prior_task[domain]) + out[:, 8:11]
        # A held-out modality cannot supply an anchor to its own forecast.
        muscle = parts[2][:, -1].reshape(-1, 15, 3)
        observed = muscle[:, :, 2].bool() & mask[:, 2, None].bool()
        muscle_base = torch.where(observed, muscle[:, :, 0], self.prior_muscle[domain, issue])
        motion_base = self.prior_motion[domain, issue]
        move = parts[3][:, -1].reshape(-1, 7, 3)
        seen = move[:, :, 2].bool() & mask[:, 3, None].bool()
        anchor = torch.cat((torch.zeros_like(move[:, :6, 0]), move[:, 6:, 0] * 2), dim=1)
        motion_base = torch.where(seen, anchor, motion_base)
        return hazard, task, muscle_base + out[:, 11:26], motion_base + out[:, 26:33]


def objective(pred, labels):
    hazard, logits, muscle, motion = pred
    at_risk, positive, task, measured_muscle, measured_motion = labels
    known = task >= 0
    index = (task + 1).clamp(0, 3)
    row = torch.arange(len(task), device=task.device)
    scoring = F.binary_cross_entropy_with_logits
    events = masked_mean(scoring(hazard[:, 0], positive, reduction="none"), at_risk)
    conditioned = masked_mean(scoring(hazard[row, index], positive, reduction="none"), at_risk & known[:, None])
    category = masked_mean(F.cross_entropy(logits, task.clamp_min(0), reduction="none"), known)
    def regression(p, y):
        value = F.smooth_l1_loss(p, torch.nan_to_num(y), beta=.25, reduction="none")
        return masked_mean(value, torch.isfinite(y))
    return events + .45 * conditioned + .45 * category + regression(muscle, measured_muscle) + regression(motion, measured_motion)

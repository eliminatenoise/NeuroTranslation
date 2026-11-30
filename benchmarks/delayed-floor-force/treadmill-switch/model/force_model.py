"""Run the frozen CPU model on force means and muscle voltage summaries."""

import argparse
from functools import lru_cache
from hashlib import file_digest
import json
import os
from pathlib import Path

for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


HERE = Path(__file__).resolve().parent
CENTERS_MS = np.arange(-150, 0, 20, dtype=np.float64)
CHUNK = 512


class ForceForecast(nn.Module):
    def __init__(self, repeats):
        super().__init__()
        self.repeats = repeats
        self.inp = nn.Linear(11, 48)
        self.history = nn.TransformerEncoderLayer(
            48, 4, dim_feedforward=96, dropout=0, activation='gelu',
            batch_first=True, norm_first=True,
        )
        self.out = nn.Sequential(nn.LayerNorm(48), nn.Linear(48, 1))

    def forward(self, sequence, hold, scale):
        state = self.inp(sequence)
        for _ in range(self.repeats):
            state = self.history(state)
        residual = self.out(state[:, -1]).squeeze(-1)
        return F.softplus(hold / scale + residual) * scale


def configure_cpu():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.set_float32_matmul_precision('highest')


@lru_cache
def load_weights(recipe, digest):
    kind = {'flat': 'walking-fit.pt', 'mixed': 'mixed-activity-fit.pt'}[recipe]
    with (HERE / kind).open('rb') as source:
        if file_digest(source, 'sha256').hexdigest() != digest:
            raise ValueError(f'Weight verification failed for {kind}.')
        source.seek(0)
        return torch.load(source, weights_only=True, map_location='cpu')


@lru_cache
def load_arm(recipe, key, passes, digest):
    weights = load_weights(recipe, digest)[key]
    if any(value.dtype != torch.float32 or not torch.isfinite(value).all() for value in weights.values()):
        raise ValueError('A parameter has an unexpected type or value.')
    model = ForceForecast(passes)
    model.load_state_dict(weights, strict=True)
    return model.eval()


def normalized(values, parameters):
    return (values - parameters['mean']) / parameters['scale']


@torch.inference_mode()
def forecast(manifest, recipe, arm, repeats, force, emg, gap):
    fit = manifest['fits'][recipe]
    seen = force.shape[1]
    sequence = np.zeros((len(force), 8, 11), dtype=np.float32)
    sequence[:, :seen, 0] = normalized(force, fit['force'][str(gap)])
    sequence[:, :seen, 1] = 1
    if emg is not None:
        sequence[:, :, 2:10] = normalized(emg, fit['emg'])
    sequence[:, :, 10] = CENTERS_MS / 160
    if not np.isfinite(sequence).all():
        raise ValueError('Values overflow the model input type.')
    hold = np.maximum(force[:, -1], 0) * .1
    scale = torch.tensor(fit['scale_N_s'], dtype=torch.float32)
    data = torch.from_numpy(sequence)
    history = torch.from_numpy(hold.astype(np.float32))
    model = load_arm(recipe, arm, repeats, fit['weights_sha256'])
    output = [model(data[i:i + CHUNK], history[i:i + CHUNK], scale).numpy()
              for i in range(0, len(force), CHUNK)]
    result = np.concatenate(output).astype(np.float64)
    if not np.isfinite(result).all():
        raise ValueError('The forecast contains nonfinite values.')
    return result

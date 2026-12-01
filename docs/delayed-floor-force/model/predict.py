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


def joint_weight(force, emg, gate):
    fitted = gate['shape_fit']
    activity = np.log1p(emg[:, :4] / fitted['emg_scale_mV'])
    shape = activity - activity.mean(axis=1, keepdims=True)
    shape = (shape / fitted['emg_shape_scale']) @ fitted['coefficient']
    mean = force.mean(axis=1, keepdims=True)
    observed = (force - mean) / np.maximum(mean, 50.0)
    discrepancy = np.sqrt(((observed - shape) ** 2).mean(axis=1))
    lower, upper = gate['full_weight_through'], gate['zero_weight_at']
    return .5 * np.clip((upper - discrepancy) / (upper - lower), 0, 1)


def read_case(data):
    if not isinstance(data, dict) or not isinstance(data.get('force_N'), list) or len(data['force_N']) != 8:
        raise ValueError('force_N needs eight chronological force means.')
    raw = data['force_N']
    observed = [i for i, reading in enumerate(raw) if reading is not None]
    if observed not in (list(range(4)), list(range(8))):
        raise ValueError('Supply all eight force readings, or use null for exactly the final four.')
    force = np.asarray([raw[i] for i in observed], dtype=np.float32)
    if force.shape != (len(observed),) or not np.isfinite(force).all():
        raise ValueError('Each available force mean must be a finite number in newtons.')
    if len(observed) == 8:
        return force, None, 0
    emg = np.asarray(data.get('emg_rms_mV'), dtype=np.float32)
    if emg.shape != (8, 8) or not np.isfinite(emg).all() or (emg < 0).any():
        raise ValueError('The delayed-force case needs an 8 × 8 table of nonnegative muscle voltage summaries.')
    return force, emg, 80


def predict(cases, manifest):
    if not cases:
        raise ValueError('Supply at least one input case.')
    parsed = [read_case(case) for case in cases]
    responses = [None] * len(cases)
    for gap in (0, 80):
        indexes = [i for i, row in enumerate(parsed) if row[2] == gap]
        if not indexes:
            continue
        force = np.stack([parsed[i][0] for i in indexes]).astype(np.float64)
        if gap == 0:
            baseline = forecast(manifest, 'mixed', 'attention_force_d3', 3, force, None, gap)
            fixed, adaptive, share = baseline, baseline, np.zeros(len(indexes))
        else:
            emg = np.stack([parsed[i][1] for i in indexes]).astype(np.float64)
            baseline = forecast(manifest, 'flat', 'attention_force_d1', 1, force, None, gap)
            joint = forecast(manifest, 'mixed', 'attention_current_emg_d3', 3, force, emg, gap)
            share = joint_weight(force, emg, manifest['gate'])
            fixed, adaptive = .5 * (baseline + joint), (1 - share) * baseline + share * joint
        for i, b, f, a, weight in zip(indexes, baseline, fixed, adaptive, share, strict=True):
            responses[i] = {
                'gap_ms': gap, 'forecast_duration_ms': 100,
                'force_only_N_s': float(b), 'fixed_blend_N_s': float(f), 'adaptive_blend_N_s': float(a),
                'adaptive_joint_share': float(weight),
            }
    return responses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='JSON case or list of cases. See example.json.')
    args = parser.parse_args()
    try:
        configure_cpu()
        payload = json.loads(args.input.read_bytes())
        manifest = json.loads((HERE / 'checkpoint.json').read_bytes())
        many = isinstance(payload, list)
        result = predict(payload if many else [payload], manifest)
        print(json.dumps(result if many else result[0], indent=2, allow_nan=False))
    except (OSError, TypeError, ValueError, RuntimeError) as error:
        parser.exit(1, f'Forecast failed. {error}\n')


if __name__ == '__main__':
    main()

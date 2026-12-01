"""Check of the published N = 47 weights of the walking-force quantity ladder (protocol section 18).

  python -B weights_check.py [--models M1,M2,M3] [--folder FOLDER]

The program needs this folder only: no recording and no private file. It
  1. compares the size and the sha256 of every file listed in WEIGHTS.json with the file on disk;
  2. loads each model from its published file and its sidecar;
  3. runs it on the synthetic input rows of EXAMPLE.json and compares the two forecasts of every row
     (new-load probability, impulse in N s) with the values stored there.

The stored values were written by the routes that issued the sealed forecasts: PyTorch for M1 and
scikit-learn for M2 and M3. This program takes other routes, so that it runs with few packages:
  M1  the forward pass written out in NumPy at 32-bit precision (numpy);
      also PyTorch when torch and safetensors are installed;
  M2  two dot products in NumPy at 64-bit precision (numpy);
  M3  the two ONNX graphs (numpy and onnxruntime).
The differences that these routes may show, and the reason for each tolerance, are in EXAMPLE.json.
The program prints one JSON object. Its exit status is 0 only when every requested part passed.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = ('M1', 'M2', 'M3')


def sha_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_bytes())


# ------------------------------------------------------------------------------------------- files
def check_files(folder, manifest):
    """Size and sha256 of every listed file."""
    out = {}
    for entry in manifest['files']:
        path = folder / entry['file']
        if not path.is_file():
            out[entry['file']] = {'present': False, 'same': False}
            continue
        size, digest = path.stat().st_size, sha_file(path)
        out[entry['file']] = {'present': True, 'bytes': size, 'sha256': digest,
                              'same': size == entry['bytes'] and digest == entry['sha256']}
    return out


def read_safetensors(path):
    """Tensors of a safetensors file as NumPy arrays, and whether the file carries a metadata block.

    Layout: 8 bytes (little-endian length of the header), a JSON header that gives dtype, shape and byte
    range of every tensor, then the tensor bytes.
    """
    data = Path(path).read_bytes()
    (length,) = struct.unpack('<Q', data[:8])
    header = json.loads(data[8:8 + length])
    body = memoryview(data)[8 + length:]
    has_metadata = '__metadata__' in header
    tensors = {}
    for name, info in header.items():
        if name == '__metadata__':
            continue
        if info['dtype'] != 'F32':
            raise ValueError(f'tensor {name} is {info["dtype"]}, expected F32')
        start, end = info['data_offsets']
        tensors[name] = np.frombuffer(body[start:end], dtype='<f4').reshape(info['shape']).copy()
    return tensors, has_metadata


def tensor_digest(tensors):
    """The tensor sha256 of the fit records: names in sorted order, each with dtype, shape and bytes."""
    digest = hashlib.sha256()
    for name in sorted(tensors):
        value = np.ascontiguousarray(tensors[name], dtype='<f4')
        digest.update(name.encode() + b'\0' + b'torch.float32' + b'\0' + json.dumps(list(value.shape)).encode() + b'\0')
        digest.update(value.tobytes())
    return digest.hexdigest()


# ------------------------------------------------------------------------------------------ inputs
def example_input(example):
    """Arrays of the example rows: EMG (rows, 10, 6) in V, own and other plate (rows, 10) in N."""
    block = example['input']
    emg = np.asarray(block['emg_rms_v'], dtype=np.float64)
    own = np.asarray(block['own_plate_force_n'], dtype=np.float64)
    other_ok = np.asarray([row is not None for row in block['other_plate_force_n']], dtype=bool)
    other = np.asarray([row if row is not None else [0.] * 10 for row in block['other_plate_force_n']], dtype=np.float64)
    return emg, own, other, other_ok


def need_complete(emg, own):
    """A forecast is issued only when all six EMG channels and the plate are valid in all ten bins."""
    if emg.ndim != 3 or emg.shape[1:] != (10, 6) or own.shape != (len(emg), 10):
        raise ValueError('expected EMG of shape (rows, 10, 6) and plate force of shape (rows, 10)')
    if not (np.isfinite(emg).all() and np.isfinite(own).all()):
        raise ValueError('every EMG bin and every bin of the plate must be a finite number')


def compact_input(emg, own):
    """Compact input of M1 and M2 (compact.py: compact_inputs, history_features) for complete rows.

    Per bin: force / 800 N; median and 80th percentile, across the usable channels, of
    log(1 + RMS / baseline), where a channel's baseline is the root mean square of its earlier bins of
    the same window (bins 4 to 10 only, since three earlier bins are required); a mask for the force;
    a mask for the two EMG summaries. Also returns persistence: latest bin's mean force x 0.1 s (N s).
    """
    need_complete(emg, own)
    available = np.ones(emg.shape, dtype=bool)
    sum_strength = np.cumsum(np.square(emg), axis=1)[:, 2:-1]
    count = np.cumsum(available, axis=1)[:, 2:-1]
    baseline = np.sqrt(sum_strength / np.maximum(count, 1))
    use = (count >= 3) & (baseline > 1e-12) & available[:, 3:]
    ratio = np.log1p(np.divide(emg[:, 3:], baseline, out=np.zeros_like(baseline), where=use))
    summary = np.zeros((len(own), 10, 2), dtype=np.float64)
    force_mask = np.ones(own.shape, dtype=bool)
    present = np.zeros_like(force_mask)
    for row, tick in np.ndindex(use.shape[:2]):
        channels = ratio[row, tick, use[row, tick]]
        if channels.size:
            summary[row, tick + 3] = np.quantile(channels, [.5, .8])
            present[row, tick + 3] = True
    values = np.concatenate(((own / 800.)[..., None], summary, force_mask[..., None], present[..., None]), axis=-1)
    return values.astype(np.float32), own[:, -1] * .1


def compact_columns(x):
    """61 columns of M2: the 50 values of the compact input, the last bin, the mean over the ten bins,
    and the last minus the first force value (compact.py: compact_columns)."""
    values = x.astype(np.float64)
    return np.column_stack((values.reshape(len(values), -1), values[:, -1], values.mean(axis=1),
                            values[:, -1, 0] - values[:, 0, 0]))


def tree_columns(emg, own, other, other_ok, center, scale, fallback):
    """185 columns of M3 and the impulse base (trees.py: tree_history, tree_features).

    Eight channels per bin: six EMG RMS (V), own plate and other plate (N), each (value - centre) / scale,
    followed by eight availability flags. A row's other plate is either available in all ten bins or not
    used at all (value 0, flag 0). Columns: 160 (ten bins of 16), the last bin (8), the mean over the bins
    (8), the last minus the first bin (8), and the impulse base: latest own-plate bin x 0.1 s.
    """
    need_complete(emg, own)
    other_ok = np.asarray(other_ok, dtype=bool)
    if not np.isfinite(other[other_ok]).all():
        raise ValueError('an available other plate needs ten finite bins')
    values = np.concatenate((emg, own[..., None], np.where(other_ok[:, None], other, 0.)[..., None]), axis=-1)
    available = np.ones(values.shape, dtype=bool)
    available[..., 7] = other_ok[:, None]
    history = np.where(available, values, 0.).astype(np.float64)
    scaled = np.where(available, (history - np.asarray(center)) / np.asarray(scale), 0.)
    encoded = np.concatenate((scaled, available), axis=-1)
    base = np.where(available[:, -1, 6], history[:, -1, 6] * .1, fallback)
    columns = np.column_stack((encoded.reshape(len(encoded), -1), scaled[:, -1], scaled.mean(axis=1),
                               scaled[:, -1] - scaled[:, 0], base))
    return columns, base


# ---------------------------------------------------------------------------------------------- M1
def _sigmoid(value):
    return 1 / (1 + np.exp(-value))


def _gru_step(x, h, w_ih, w_hh, b_ih, b_hh):
    """One GRU step in PyTorch's layout: the rows of the weights are the reset, update and new gates."""
    width = h.shape[1]
    gi = x @ w_ih.T + b_ih
    gh = h @ w_hh.T + b_hh
    reset = _sigmoid(gi[:, :width] + gh[:, :width])
    update = _sigmoid(gi[:, width:2 * width] + gh[:, width:2 * width])
    new = np.tanh(gi[:, 2 * width:] + reset * gh[:, 2 * width:])
    return (1 - update) * new + update * h


def m1_raw(tensors, x, passes=3):
    """Forward pass of the compact recurrent model at 32-bit precision: (rows, 2) = [logit without the
    prior, impulse correction in N s]."""
    x = np.asarray(x, dtype=np.float32)
    weight, bias = tensors['conv.weight'], tensors['conv.bias']
    padded = np.concatenate((np.zeros((len(x), 2, x.shape[2]), dtype=np.float32), x), axis=1)
    steps = []
    for t in range(x.shape[1]):  # causal convolution over the bins t - 2, t - 1 and t
        v = np.einsum('nkc,ock->no', padded[:, t:t + 3], weight) + bias
        steps.append(v * _sigmoid(v))
    h = np.zeros((len(x), weight.shape[0]), dtype=np.float32)
    for v in steps:
        h = _gru_step(v, h, tensors['recurrent.weight_ih_l0'], tensors['recurrent.weight_hh_l0'],
                      tensors['recurrent.bias_ih_l0'], tensors['recurrent.bias_hh_l0'])
    summary = state = h
    for _ in range(passes):
        state = _gru_step(summary, state, tensors['shared_step.weight_ih'], tensors['shared_step.weight_hh'],
                          tensors['shared_step.bias_ih'], tensors['shared_step.bias_hh'])
    return (state @ tensors['out.weight'].T + tensors['out.bias']).astype(np.float32)


def m1_finish(raw, persistence, prior):
    log_odds = math.log(prior / (1 - prior)) + raw[:, 0].astype(np.float64)
    return 1 / (1 + np.exp(-log_odds)), persistence + raw[:, 1].astype(np.float64)


def m1_forecast(folder, sidecar, emg, own):
    tensors, _ = read_safetensors(folder / sidecar['file'])
    x, persistence = compact_input(emg, own)
    return m1_finish(m1_raw(tensors, x, sidecar['architecture']['refinement_passes']), persistence, sidecar['load_prior'])


def m1_forecast_torch(folder, sidecar, emg, own):
    """The same model through PyTorch, as in the sealed fit. Returns None when torch is not installed."""
    try:
        import torch
        from safetensors.torch import load_file
        from torch import nn
        from torch.nn import functional as F
    except ImportError:
        return None

    width = sidecar['architecture']['width']
    passes = sidecar['architecture']['refinement_passes']

    class RecordedForecast(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Conv1d(5, width, 3)
            self.recurrent = nn.GRU(width, width, batch_first=True)
            self.shared_step = nn.GRUCell(width, width)
            self.out = nn.Linear(width, 2)

        def forward(self, inputs):
            encoded = F.silu(self.conv(F.pad(inputs.transpose(1, 2), (2, 0)))).transpose(1, 2)
            steps, _ = self.recurrent(encoded)
            summary = state = steps[:, -1]
            for _ in range(passes):
                state = self.shared_step(summary, state)
            return self.out(state)

    torch.set_num_threads(1)
    model = RecordedForecast().float().eval()
    model.load_state_dict(load_file(str(folder / sidecar['file']), device='cpu'), strict=True)
    x, persistence = compact_input(emg, own)
    with torch.inference_mode():
        raw = model(torch.from_numpy(np.ascontiguousarray(x))).numpy()
    return m1_finish(raw, persistence, sidecar['load_prior'])


# ---------------------------------------------------------------------------------------------- M2
def m2_forecast(folder, sidecar, emg, own):
    with np.load(folder / sidecar['file'], allow_pickle=False) as stored:
        arrays = {name: stored[name] for name in stored.files}
    x, persistence = compact_input(emg, own)
    columns = compact_columns(x)
    logit = columns @ arrays['load_coefficients'] + arrays['load_intercept']
    impulse = columns @ arrays['impulse_residual_coefficients'] + arrays['impulse_residual_intercept'] + persistence
    return 1 / (1 + np.exp(-logit)), impulse


# ---------------------------------------------------------------------------------------------- M3
def m3_sessions(folder, sidecar):
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return {name: ort.InferenceSession(str(folder / sidecar['files'][name]), sess_options=options,
                                       providers=['CPUExecutionProvider']) for name in ('load', 'impulse_residual')}


def m3_forecast(folder, sidecar, emg, own, other, other_ok, sessions=None):
    sessions = sessions or m3_sessions(folder, sidecar)
    columns, base = tree_columns(emg, own, other, other_ok, sidecar['center'], sidecar['scale'],
                                 sidecar['missing_force_fallback_ns'])
    feed = {sidecar['onnx']['input_name']: columns.astype(np.float32)}
    probability = sessions['load'].run(None, feed)[1][:, 1].astype(np.float64)
    residual = sessions['impulse_residual'].run(None, feed)[0].reshape(-1).astype(np.float64)
    return probability, residual + base


# ------------------------------------------------------------------------------------------- check
def compare(got, expected, tolerance):
    probability = float(np.max(np.abs(got[0] - np.asarray(expected['new_load_probability'], dtype=np.float64))))
    impulse = float(np.max(np.abs(got[1] - np.asarray(expected['impulse_ns'], dtype=np.float64))))
    return {'rows': int(len(got[0])), 'largest_difference_probability': probability,
            'largest_difference_impulse_ns': impulse,
            'within_tolerance': bool(probability <= tolerance['new_load_probability'] and impulse <= tolerance['impulse_ns'])}


def run(folder=HERE, models=MODELS):
    folder = Path(folder)
    manifest = read_json(folder / 'WEIGHTS.json')
    example = read_json(folder / 'EXAMPLE.json')
    emg, own, other, other_ok = example_input(example)
    report = {'files': check_files(folder, manifest), 'models': {}}
    report['files_same'] = all(entry['same'] for entry in report['files'].values())
    for name in models:
        sidecar = read_json(folder / manifest['models'][name]['sidecar'])
        expected, tolerance = example['expected'][name], example['tolerance'][name]
        part = {}
        try:
            if name == 'M1':
                tensors, has_metadata = read_safetensors(folder / sidecar['file'])
                part['file_has_no_metadata'] = not has_metadata
                part['tensor_sha256_same'] = tensor_digest(tensors) == sidecar['tensor_sha256']
                part['parameters'] = int(sum(value.size for value in tensors.values()))
                part['numpy'] = compare(m1_forecast(folder, sidecar, emg, own), expected, tolerance)
                through_torch = m1_forecast_torch(folder, sidecar, emg, own)
                if through_torch is None:
                    part['torch'] = 'not run: torch and safetensors are not installed'
                else:
                    part['torch'] = compare(through_torch, expected, tolerance)
                    part['torch']['identical_to_stored_values'] = bool(
                        np.array_equal(through_torch[0], np.asarray(expected['new_load_probability']))
                        and np.array_equal(through_torch[1], np.asarray(expected['impulse_ns'])))
                part['passed'] = (part['file_has_no_metadata'] and part['tensor_sha256_same']
                                  and part['numpy']['within_tolerance']
                                  and (isinstance(part['torch'], str) or part['torch']['within_tolerance']))
            elif name == 'M2':
                part['numpy'] = compare(m2_forecast(folder, sidecar, emg, own), expected, tolerance)
                part['passed'] = part['numpy']['within_tolerance']
            else:
                part['onnx'] = compare(m3_forecast(folder, sidecar, emg, own, other, other_ok), expected, tolerance)
                part['passed'] = part['onnx']['within_tolerance']
        except ImportError as error:
            part = {'passed': False, 'not_run': f'{error.name} is not installed'}
        report['models'][name] = part
    report['passed'] = bool(report['files_same'] and all(part['passed'] for part in report['models'].values()))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--models', default=','.join(MODELS), help='comma-separated: M1, M2, M3 (default: all three)')
    ap.add_argument('--folder', default=str(HERE), help='folder with WEIGHTS.json (default: the folder of this program)')
    args = ap.parse_args()
    models = tuple(name for name in args.models.split(',') if name)
    if not models or any(name not in MODELS for name in models):
        ap.error('--models takes M1, M2 and M3')
    report = run(args.folder, models)
    print(json.dumps(report, indent=1))
    sys.exit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

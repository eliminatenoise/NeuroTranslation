"""S0 part 0d: the measured EMG amplitude reference of the 18 known training people (environment T, ezc3d).

For every EMG channel of the Van Criekinge walk files (Voltage.<side><muscle>, muscles ERS, BF, GAS, RF, ST, TA, VL)
this computes the walking-scale EMG feature, RMS volts per non-overlapping 20 ms bin of the original voltages (no
filter, no envelope, no normalisation; bins start at sample 0, so they end on the issue grid t = 199 + 20k), over each
whole walk, leaving out bins in which every sample is exactly 0 V (end-of-file padding). Per person and channel it keeps 1001 quantiles (probabilities 0, 0.001, ..., 1) of the person's bins, so
every person weighs the same in any pooled distribution. Pooled people-equal quantiles are given for all 18 people and,
for each inner fold of PROTOCOL.md 5.5, for the people outside that fold. These are the targets of the CR-EMG
amplitude map (PROTOCOL.md 7.6). Also reported, descriptively: bins at the recording limit, the median frequency of
each channel and the between-person spread of channel amplitude.

Training people only: the 54 walk files of PROTOCOL.json, each checked against its recorded sha256 before it is read.
Usage: python -I emg_reference.py <PROTOCOL.json> <ALLOCATION.json> <out.npz> <out.json>
The walk folders are given in PHYSICS_SOURCE_VC_WALKS (os.pathsep-separated), as for vc_read.py.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vc_read  # noqa: E402

PROTOCOL_SHA256 = '6dc2af9f1b77c7e86ba86a607a57bccfb6de3da408571fb289a9f654cae4e13b'
ALLOCATION_SHA256 = '295b01b51bf3dcad7eafe0dbf52dc11814e5bcc90499597994aa14d2c7594d21'
MUSCLES = ('ERS', 'BF', 'GAS', 'RF', 'ST', 'TA', 'VL')
CHANNELS = tuple(f'Voltage.{s}{m}' for s in ('L', 'R') for m in MUSCLES)
WALKING_SCALE_SIX = ('Voltage.LBF', 'Voltage.LERS', 'Voltage.LGAS', 'Voltage.LRF', 'Voltage.LST', 'Voltage.RERS')
PROBS = np.linspace(0.0, 1.0, 1001)
BIN = 20
LIMIT_V = 1.25


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_emg(path):
    import ezc3d
    c = ezc3d.c3d(str(path))
    p = c['parameters']['ANALOG']
    labels = [str(s).strip() for s in p['LABELS']['value']]
    units = [str(s).strip() for s in p['UNITS']['value']]
    assert float(np.asarray(p['RATE']['value']).item()) == 1000.0
    scale = np.asarray(p['SCALE']['value'], np.float64)
    offset = np.asarray(p['OFFSET']['value'], np.float64)
    gen = float(np.asarray(p['GEN_SCALE']['value']).ravel()[0])
    a = c['data']['analogs'][0].astype(np.float64)
    out = {}
    for ch in CHANNELS:
        if ch in labels:
            assert labels.count(ch) == 1, ch
            i = labels.index(ch)
            assert units[i] == 'V' and scale[i] == 1.0 and offset[i] == 0.0 and gen == 1.0, (ch, units[i])
            x = a[i]
            assert np.all(np.isfinite(x))
            out[ch] = x
    return out


def median_frequency(x):
    f, pxx = signal.welch(x - x.mean(), fs=1000.0, nperseg=256)
    band = (f >= 20) & (f <= 450)
    c = np.cumsum(pxx[band])
    return float(f[band][np.searchsorted(c, c[-1] / 2)])


def pooled_quantiles(per_person):
    """People-equal pooled quantiles: each person's 1001 quantiles enter as an equal-size sample."""
    return np.quantile(np.concatenate(per_person), PROBS)


def main():
    proto_p, alloc_p, out_npz, out_json = (Path(a) for a in sys.argv[1:5])
    proto_raw, alloc_raw = proto_p.read_bytes(), alloc_p.read_bytes()
    assert sha(proto_raw) == PROTOCOL_SHA256 and sha(alloc_raw) == ALLOCATION_SHA256
    proto, alloc = json.loads(proto_raw), json.loads(alloc_raw)
    members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
    people = sorted(set(proto['people']['training_known']['earlier_fit_role'])
                    | set(proto['people']['training_known']['earlier_validation_role']))
    assert len(members) == 54 and len(people) == 18 and {m['subject_code'] for m in members} == set(people)
    folds = alloc['inner_folds']['fold_of_18']
    bins = {(s, ch): [] for s in people for ch in CHANNELS}
    mdf = {(s, ch): [] for s in people for ch in CHANNELS}
    at_limit = {(s, ch): 0 for s in people for ch in CHANNELS}
    zero_bins = {(s, ch): 0 for s in people for ch in CHANNELS}
    walks = []
    for m in members:
        path = vc_read.walk_path(m['archive_member'])
        raw = path.read_bytes()
        assert len(raw) == m['decoded_bytes'] and sha(raw) == m['decoded_sha256'], m['archive_member']
        emg = read_emg(path)
        s = m['subject_code']
        for ch, x in emg.items():
            xb = x[: (len(x) // BIN) * BIN].reshape(-1, BIN)
            pad = np.all(xb == 0.0, axis=1)      # end-of-file padding: every sample exactly 0 V
            zero_bins[(s, ch)] += int(pad.sum())
            xb = xb[~pad]
            bins[(s, ch)].append(np.sqrt(np.mean(xb ** 2, axis=1)))
            at_limit[(s, ch)] += int(np.sum(np.max(np.abs(xb), axis=1) >= LIMIT_V - 1e-4))
            mdf[(s, ch)].append(median_frequency(x))
        walks.append({'subject_code': s, 'author_trial_index': m['author_trial_index'], 'sha256': m['decoded_sha256'],
                      'samples': int(len(next(iter(emg.values())))), 'channels': sorted(emg)})
    arrays = {'probs': PROBS}
    summary = {}
    for ch in CHANNELS:
        with_ch = [s for s in people if bins[(s, ch)]]
        per_q = {s: np.quantile(np.concatenate(bins[(s, ch)]), PROBS) for s in with_ch}
        for s, q in per_q.items():
            arrays[f'person|{s}|{ch}'] = q
        if not with_ch:
            summary[ch] = {'people': 0}
            continue
        pooled = pooled_quantiles(list(per_q.values()))
        arrays[f'pooled|all18|{ch}'] = pooled
        fold_info = {}
        for k in range(4):
            fit = [s for s in with_ch if folds[s] != k]
            if fit:
                arrays[f'pooled|fit_fold{k}|{ch}'] = pooled_quantiles([per_q[s] for s in fit])
            fold_info[f'fold{k}_fit_people'] = len(fit)
        med = np.array([per_q[s][500] for s in with_ch])
        nb = sum(sum(len(b) for b in bins[(s, ch)]) for s in with_ch)
        summary[ch] = {
            'people': len(with_ch), 'walks': sum(len(bins[(s, ch)]) for s in with_ch), 'bins': nb,
            'in_walking_scale_six': ch in WALKING_SCALE_SIX,
            'pooled_bin_rms_v': {'p01': float(pooled[10]), 'p05': float(pooled[50]), 'p25': float(pooled[250]),
                                 'p50': float(pooled[500]), 'p75': float(pooled[750]), 'p95': float(pooled[950]),
                                 'p99': float(pooled[990]), 'max': float(pooled[-1])},
            'between_person_sd_of_log_median_bin_rms': float(np.std(np.log(med), ddof=1)) if len(med) > 1 else None,
            'bins_touching_limit': int(sum(at_limit[(s, ch)] for s in with_ch)),
            'all_zero_bins_left_out': int(sum(zero_bins[(s, ch)] for s in with_ch)),
            'median_frequency_hz': {'median_over_people': float(np.median([np.median(mdf[(s, ch)]) for s in with_ch])),
                                    'range_over_people': [float(min(np.median(mdf[(s, ch)]) for s in with_ch)),
                                                          float(max(np.median(mdf[(s, ch)]) for s in with_ch))]},
            **fold_info}
    np.savez(out_npz, **arrays)
    rec = {'schema': 'physics-source-s0-emg-reference', 'what': 'measured EMG amplitude reference, training people only',
           'feature': 'RMS volts per non-overlapping 20 ms bin of the original voltages, bins from sample 0 (walking-scale EMG input)',
           'people': people, 'walks_read': len(walks), 'all_sha256_matched': True,
           'inner_folds_of_18': folds, 'probabilities': '0 to 1 in steps of 0.001',
           'channels': summary, 'walks': walks,
           'inputs_sha256': {'PROTOCOL.json': PROTOCOL_SHA256, 'ALLOCATION.json': ALLOCATION_SHA256},
           'code_sha256': {'emg_reference.py': sha(Path(__file__).read_bytes()), 'vc_read.py': sha((HERE / 'vc_read.py').read_bytes())},
           'output_npz_sha256': sha(Path(out_npz).read_bytes())}
    Path(out_json).write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps({ch: (v.get('people'), v.get('pooled_bin_rms_v', {}).get('p50')) for ch, v in summary.items()}))


if __name__ == '__main__':
    main()

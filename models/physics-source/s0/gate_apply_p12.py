"""Plates 1-2 judge of simulated walks (lead decision 3 in LEAD-DECISIONS.json; thresholds GATE-THRESHOLDS-P12.json).

gate_apply.py stays as pinned (plates 1-4, a record). This file reuses its functions unchanged and differs in the
plates only. NumPy only (environment B or T). Simulated values only.

per_walk(raw, G): gate_apply.per_walk with the plates 1-2 thresholds file. Its quantities are per-foot floor forces of
  the simulated body (no plate enters them); the stance-time range it applies is the plates 1-2 range of the file.
traversal_rows(raw, facts, label): the same virtual-laboratory traversals as gate_apply.traversal_rows (same layouts,
  crops, plate offset and noise draws, in the same order from the same seed), passed through the section-6 task code;
  keeps the joint-box rows of plates 1 and 2 only and returns the confirmed onsets per traversal on plates 1 and 2.
corpus(X_list, onset_list, G): the per-generator criteria over the passing walks: joint box (gate_apply.box_inside)
  on the plate 1-2 rows, and the mean onsets per traversal on plates 1 and 2 against the frozen plate 1 and 2 ranges.
same_draws_check(raw, facts, label): runs the loop of this file without the plate restriction and compares its rows
  and onsets with gate_apply.traversal_rows; they must be equal (the two files then differ in the plates only).

Usage (check only): python -I gate_apply_p12.py <GATE-THRESHOLDS-P12.json> <LAB-FACTS.json> <recorded walk .npz> <out json>
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate_apply as ga  # noqa: E402
import task_definition as task  # noqa: E402
import vlab_sensors as vs  # noqa: E402

PLATES = (1, 2)
SCHEMA = 'physics-source-gate-thresholds-p12-v1'


def check_gate(G):
    assert G.get('schema') == SCHEMA and tuple(G.get('plates', ())) == PLATES, 'not the plates 1-2 thresholds file'
    assert sorted(G['per_generator']['onset_rate_per_traversal']['plates']) == [str(k) for k in PLATES]


def per_walk(raw, G):
    check_gate(G)
    return ga.per_walk(raw, G)


def _traversals(raw, facts, label, plates):
    """The loop of gate_apply.traversal_rows with a plate selection on the joint-box rows."""
    share, y_line, pairs = ga.lab_inputs(facts)
    rng = vs.seeded_rng(f'physics-source-vlab-v1|{label}')
    n = len(raw['foot_fz_pre'])
    layouts, centres, _ = vs.build_layouts(raw['pelvis_xyz'][:, :2], rng, share, y_line)
    plate_f = vs.plate_signals(raw['contacts_pre'], layouts, n)
    crops = vs.crops(centres, n, rng)
    bw = float(raw['mass_kg']) * ga.G_VLAB
    feats, onsets, travs = [], [], []
    for c in crops:
        if not c['inside_steady_walk']:
            continue
        j, a, L = c['layout'], c['start_step'], c['samples']
        noisy, drawn = vs.add_plate_noise(plate_f[j, a:a + L], pairs, rng)
        rows = task.walk_rows(noisy)
        hist = rows['force_bins_n'].mean(axis=1)
        sel = rows['inputs_ok'] & (hist >= ga.LOADED_N) & np.isfinite(rows['impulse_ns']) & np.isin(rows['plate'], plates)
        feats.append(np.column_stack([hist[sel] / bw, rows['force_bins_n'][sel].max(axis=1) / bw, rows['impulse_ns'][sel] / bw]))
        _, ons = task.plate_states(noisy, np.isfinite(noisy))
        onsets.append([int(len(ons[k - 1])) for k in plates])
        travs.append({'layout': j, 'start_step': a, 'samples': L, 'onsets_per_plate': {str(k): o for k, o in zip(plates, onsets[-1])},
                      'box_rows': int(sel.sum()),
                      'box_rows_by_plate': {str(k): int((sel & (rows['plate'] == k)).sum()) for k in plates},
                      'noise_offset_sd_n': drawn})
    X = np.vstack(feats) if feats else np.zeros((0, 3))
    return X, np.asarray(onsets, dtype=float).reshape(-1, len(plates)), travs


def traversal_rows(raw, facts, label):
    return _traversals(raw, facts, label, PLATES)


def corpus(X_list, onset_list, G):
    """Per-generator criteria over the plate 1-2 rows and traversals of passing walks."""
    check_gate(G)
    if not X_list or sum(len(x) for x in X_list) == 0:
        return {'plates': list(PLATES), 'rows': 0, 'traversals': 0, 'joint_box_share': None, 'onset_rate_per_plate': None,
                'criteria': {'joint_box': False, 'onset_rate': False}, 'pass': False}
    X = np.vstack(X_list)
    O = np.vstack([o for o in onset_list if len(o)])
    share = float(ga.box_inside(X, G).mean())
    rates = O.mean(axis=0)
    pl = G['per_generator']['onset_rate_per_traversal']['plates']
    ok_rate = {str(k): bool(pl[str(k)]['low'] <= rates[i] <= pl[str(k)]['high']) for i, k in enumerate(PLATES)}
    crit = {'joint_box': share >= G['per_generator']['joint_box']['min_share_inside_jointly'], 'onset_rate': all(ok_rate.values())}
    return {'plates': list(PLATES), 'rows': int(len(X)), 'traversals': int(len(O)), 'joint_box_share': share,
            'onset_rate_per_plate': {str(k): float(rates[i]) for i, k in enumerate(PLATES)}, 'onset_rate_ok_per_plate': ok_rate,
            'feature_quantiles': {'p05': np.percentile(X, 5, axis=0).tolist(), 'median': np.median(X, axis=0).tolist(),
                                  'p95': np.percentile(X, 95, axis=0).tolist()},
            'criteria': crit, 'pass': bool(all(crit.values()))}


def same_draws_check(raw, facts, label):
    X4, O4, T4 = ga.traversal_rows(raw, facts, label)
    Xa, Oa, Ta = _traversals(raw, facts, label, (1, 2, 3, 4))
    X2, O2, T2 = traversal_rows(raw, facts, label)
    same = bool(X4.shape == Xa.shape and np.array_equal(X4, Xa) and np.array_equal(O4, Oa)
                and [t['noise_offset_sd_n'] for t in T4] == [t['noise_offset_sd_n'] for t in Ta] == [t['noise_offset_sd_n'] for t in T2]
                and [(t['layout'], t['start_step'], t['samples']) for t in T4] == [(t['layout'], t['start_step'], t['samples']) for t in T2])
    return {'label': label, 'all_plates_rows_equal_pinned': same, 'traversals': len(T4), 'rows_plates_1_4': int(len(X4)),
            'rows_plates_1_2': int(len(X2)), 'onsets_plates_1_2_equal_pinned_columns': bool(np.array_equal(O2, O4[:, :2])),
            'rows_plates_1_2_by_plate': {k: int(sum(t['box_rows_by_plate'][k] for t in T2)) for k in ('1', '2')}}


def main(gate_p, facts_p, walk_p, out_p):
    G = json.loads(Path(gate_p).read_text())
    facts = json.loads(Path(facts_p).read_text())
    raw = dict(np.load(walk_p))
    chk = same_draws_check(raw, facts, 'check|' + Path(walk_p).parent.name)
    X, O, _ = traversal_rows(raw, facts, 'check|' + Path(walk_p).parent.name)
    out = {'schema': 'physics-source-s0-gate-apply-p12-check',
           'purpose': 'the plates 1-2 judge and the pinned judge differ in the plates only; no generator is judged here',
           'sha256': {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in ('gate_apply_p12.py', 'gate_apply.py', 'task_definition.py', 'vlab_sensors.py')},
           'gate_thresholds_p12_sha256': hashlib.sha256(Path(gate_p).read_bytes()).hexdigest(),
           'walk': {'kind': 'simulated (existing S0 recording; not a G4 walk)', 'sha256': hashlib.sha256(Path(walk_p).read_bytes()).hexdigest()},
           'check': chk, 'corpus_function_runs': corpus([X], [O], G)['traversals'] == len(O)}
    assert chk['all_plates_rows_equal_pinned'] and chk['onsets_plates_1_2_equal_pinned_columns']
    Path(out_p).write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:5])

"""G4 engineering trials (environment B, simulation only): one tracking design on one body (nominal by default) with
contact-consistent references of training-people walks, up to 12 s each. Every run appends one record to the attempt
register (JSON lines): design, configuration, code sha256, per-walk survival, tracking numbers and the frozen plates
1-2 gate's per-walk criteria (GATE-THRESHOLDS-P12.json, gate_apply_p12.per_walk). Raw arrays of each walk are saved in
the private folder when asked.

Usage: python -I g4c_trials.py <refs dir> <GATE-THRESHOLDS-P12.json> <attempts.jsonl> <design> <label> [keys ...]
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs  # noqa: E402
import gate_apply_p12 as gp  # noqa: E402
import g4_reference as gr  # noqa: E402
import g4_track as gt  # noqa: E402
import g4c_track as ct  # noqa: E402
import g4c_designs as dz  # noqa: E402

CODE = ('g4c_trials.py', 'g4c_track.py', 'g4c_reference.py', 'g4c_designs.py', 'g4c_control.py', 'g4_track.py',
        'gate_apply.py', 'gate_apply_p12.py', 'body_scaling.py')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(refs_dir, gate_p, attempts_p, design, label, keys):
    G = json.loads(Path(gate_p).read_text())
    nom = bs.Nominal()
    gt.set_nominal(nom)
    row = nom.unit_row()
    row.update({'stature_m': 1.70, 'speed_factor': 1.0})
    body = os.environ.get('G4C_BODY')
    if body:
        row = dict(json.loads(body))
    m, _, _ = bs.build(row, nom)
    kin = gr.Kin(m)
    cls, kw, ref_kw = dz.get(design)
    kw.update(json.loads(os.environ.get('G4C_KW', '{}')))
    ref_kw.update(json.loads(os.environ.get('G4C_REF_KW', '{}')))
    save_dir = os.environ.get('G4C_SAVE')
    horizon = float(os.environ.get('G4C_HORIZON', '12'))
    rec = {'schema': 'physics-source-s0-g4c-attempt', 'label': label, 'design': design, 'tracker_kw': kw,
           'reference_kw': ref_kw, 'body': row.get('body_id', 'NOMINAL'), 'horizon_s': horizon,
           'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'code_sha256': {f: sha(HERE / f) for f in CODE if (HERE / f).exists()},
           'gate_sha256': sha(gate_p), 'refs_dir': Path(refs_dir).name, 'judge': 'gate_apply_p12.per_walk',
           'cpu_affinity': sorted(os.sched_getaffinity(0)), 'walks': {}}
    for key in keys:
        ref = gt.load_ref(Path(refs_dir) / f'REF-{key}.npz')
        br, meta = ct.make_reference(m, kin, ref, row, horizon_s=horizon, **ref_kw)
        raw, info = ct.walk(m, kin, br, cls, horizon_s=horizon, tracker_kw=kw)
        pw = gp.per_walk(raw, G)
        w = {'fell_at_s': info['fell_at_s'], 'sim_s': info['sim_s'], 'wall_s': info['wall_s'],
             'wall_per_sim_s': info['wall_s'] / max(info['sim_s'], 1e-9),
             'track': {k: v for k, v in info.items() if k.startswith('track') or k == 'activation_mean'},
             'reference': {k: v for k, v in meta.items() if k != 'contact_report'},
             'reference_contact': meta['contact_report'],
             'gate_pass': pw['pass'], 'gate_failed': pw.get('failed'),
             'gate_numbers': {k: v for k, v in pw.items() if k not in ('criteria', 'failed', 'pass')}}
        rec['walks'][key] = w
        print(design, label, key, 'fell', info['fell_at_s'], 'pass', pw['pass'], pw.get('failed'),
              'wall', round(info['wall_s'], 1), {k: (round(v, 3) if isinstance(v, float) else v) for k, v in w['gate_numbers'].items()
                                                  if k in ('speed_m_s', 'cadence_steps_min', 'double_support_median', 'flight_fraction',
                                                           'residual_force_rms_bw', 'closure_steady')}, flush=True)
        if save_dir:
            Path(save_dir).mkdir(parents=True, exist_ok=True)
            np.savez_compressed(Path(save_dir) / f'{label}-{key}.npz', **{k: v for k, v in raw.items() if isinstance(v, np.ndarray)})
    rec['finished_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    with open(attempts_p, 'a') as f:
        f.write(json.dumps(rec, default=float) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5],
         sys.argv[6:] or ['SUBJ011_1', 'SUBJ062_1', 'SUBJ112_1'])

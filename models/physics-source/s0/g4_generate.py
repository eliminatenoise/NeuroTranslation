"""G4 generation on table bodies (PROTOCOL.md 7.5 and 7.7; environment B). Simulated, reference-tracking values only.

For each body of ALLOCATION.json in an index range: build the body (body_scaling.build), take its three reference walks
by the protocol's sha256 rule over the reference walks present in the references folder (in step S0: the 54 walks of
the 18 known training people), retarget each to the body (g4c_track.make_reference), run one 12 s tracking walk with
the controller setting of the setting file (g4c_track.walk) and judge it with the frozen plates 1-2 gate
(gate_apply_p12.per_walk). A walk that passes also goes through the virtual laboratory (gate_apply_p12.traversal_rows)
for the corpus-level criteria: its rows and onsets are kept, and its raw arrays when a raw folder is given.
One JSON record per body; a body that already has a record is skipped, so an interrupted run resumes.

Usage: python -I g4_generate.py <ALLOCATION.json> <refs dir> <GATE-THRESHOLDS-P12.json> <LAB-FACTS.json> <setting json>
       <out dir> <first index> <last index> <lane> <lanes> [raw dir]
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs  # noqa: E402
import gate_apply_p12 as gp  # noqa: E402
import g4_reference as gr  # noqa: E402
import g4_track as gt  # noqa: E402
import g4c_track as ct  # noqa: E402
import g4c_designs as dz  # noqa: E402

CODE = ('g4_generate.py', 'g4c_track.py', 'g4c_reference.py', 'g4c_designs.py', 'g4c_control.py', 'g4_track.py',
        'g4_reference.py', 'gate_apply.py', 'gate_apply_p12.py', 'body_scaling.py', 'vlab_sensors.py', 'vlab_record.py',
        'task_definition.py')
HORIZON_S = 12.0
REF_RULE = 'physics-source-g4-ref-v1'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def reference_pool(refs_dir):
    """(subject code, author trial index) of every reference walk in the folder that was built without error."""
    idx = json.loads((Path(refs_dir) / 'REFERENCES.json').read_text())
    pool = []
    for w in idx['walks']:
        if w.get('ok') and (Path(refs_dir) / f"REF-{w['key']}.npz").exists():
            subj, trial = w['key'].split('_')
            pool.append((subj, int(trial)))
    return sorted(pool)


def reference_assignment(body_id, pool):
    """Walk w (0, 1, 2) takes the pool walk with the smallest sha256 of 'rule|body id|w|subject code|trial index'."""
    out = []
    for w in range(3):
        out.append(min(pool, key=lambda p: hashlib.sha256(f'{REF_RULE}|{body_id}|{w}|{p[0]}|{p[1]}'.encode()).hexdigest()))
    return out


def model_sha256(m):
    buf = np.empty(mujoco.mj_sizeModel(m), np.uint8)
    mujoco.mj_saveModel(m, None, buf)
    return hashlib.sha256(buf.tobytes()).hexdigest()


def one_body(row, nom, pool, refs_dir, G, facts, setting, cls, raw_dir, rows_dir):
    t0 = time.perf_counter()
    m, _, binfo = bs.build(row, nom)
    kin = gr.Kin(m)
    rec = {'schema': 'physics-source-s0-g4-body', 'generator': 'G4', 'kind': 'simulated, reference-tracking',
           'licence_class': 'clean', 'body_id': row['body_id'], 'body': row, 'compiled_model_sha256': model_sha256(m),
           'build_s': binfo['build_s'], 'setting': setting['name'], 'horizon_s': HORIZON_S, 'walks': []}
    for w, (subj, trial) in enumerate(reference_assignment(row['body_id'], pool)):
        key = f'{subj}_{trial}'
        label = f"G4|{row['body_id']}|w{w}|{key}"
        wr = {'w': w, 'label': label, 'reference': {'subject_code': subj, 'author_trial_index': trial}}
        try:
            ref = gt.load_ref(Path(refs_dir) / f'REF-{key}.npz')
            br, meta = ct.make_reference(m, kin, ref, row, horizon_s=HORIZON_S, report=False, **setting['reference_kw'])
            raw, info = ct.walk(m, kin, br, cls, horizon_s=HORIZON_S, tracker_kw=dict(setting['tracker_kw']))
            pw = gp.per_walk(raw, G)
            wr.update({'reference_retarget': {k: v for k, v in meta.items() if k != 'contact_report'},
                       'fell_at_s': info['fell_at_s'], 'sim_s': info['sim_s'], 'wall_s': info['wall_s'],
                       'track': {k: v for k, v in info.items() if k.startswith('track') or k == 'activation_mean'},
                       'gate_pass': bool(pw['pass']), 'gate_failed': pw.get('failed'),
                       'gate_criteria': pw.get('criteria'),
                       'gate_numbers': {k: v for k, v in pw.items() if k not in ('criteria', 'failed', 'pass')}})
            if pw['pass']:
                X, O, travs = gp.traversal_rows(raw, facts, label)
                wr['traversals'] = len(travs)
                wr['box_rows'] = int(len(X))
                np.savez_compressed(Path(rows_dir) / f"{row['body_id']}-w{w}.npz", X=X, O=O)
                if raw_dir:
                    np.savez_compressed(Path(raw_dir) / f"{row['body_id']}-w{w}.npz",
                                        **{k: v for k, v in raw.items() if isinstance(v, np.ndarray)})
        except Exception as e:  # a walk that cannot be built or simulated is a failed walk, with the reason kept
            wr.update({'gate_pass': False, 'gate_failed': ['error'], 'error': f'{type(e).__name__}: {e}'[:400]})
        rec['walks'].append(wr)
    rec['walks_passing'] = int(sum(w['gate_pass'] for w in rec['walks']))
    rec['body_pass'] = rec['walks_passing'] >= 2
    rec['wall_s'] = time.perf_counter() - t0
    return rec


def main(alloc_p, refs_dir, gate_p, facts_p, setting_p, out_dir, first, last, lane, lanes, raw_dir=None):
    G = json.loads(Path(gate_p).read_text())
    facts = json.loads(Path(facts_p).read_text())
    setting = json.loads(Path(setting_p).read_text())
    table = json.loads(Path(alloc_p).read_text())['bodies']['table']
    out = Path(out_dir)
    (out / 'bodies').mkdir(parents=True, exist_ok=True)
    (out / 'rows').mkdir(parents=True, exist_ok=True)
    if raw_dir:
        Path(raw_dir).mkdir(parents=True, exist_ok=True)
    nom = bs.Nominal()
    gt.set_nominal(nom)
    pool = reference_pool(refs_dir)
    cls, kw0, ref_kw0 = dz.get(setting['design'])
    setting['tracker_kw'] = {**kw0, **setting['tracker_kw']}        # design defaults, then the setting (as g4c_trials.py)
    setting['reference_kw'] = {**ref_kw0, **setting['reference_kw']}
    head = {'code_sha256': {f: sha(HERE / f) for f in CODE if (HERE / f).exists()}, 'gate_sha256': sha(gate_p),
            'allocation_sha256': sha(alloc_p), 'setting_sha256': sha(setting_p), 'lab_facts_sha256': sha(facts_p),
            'references_index_sha256': sha(Path(refs_dir) / 'REFERENCES.json'), 'reference_pool_walks': len(pool),
            'judge': 'gate_apply_p12.per_walk', 'mujoco': mujoco.__version__,
            'cpu_affinity': sorted(os.sched_getaffinity(0))}
    for i in range(first, last + 1):
        if (i - first) % lanes != lane:
            continue
        row = table[i]
        assert row['sobol_index'] == i and row['body_id'] == f'B{i:04d}'
        f = out / 'bodies' / f"{row['body_id']}.json"
        if f.exists():
            continue
        rec = one_body(row, nom, pool, refs_dir, G, facts, setting, cls, raw_dir, out / 'rows')
        rec.update(head)
        rec['finished_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        tmp = f.with_suffix('.tmp')
        tmp.write_text(json.dumps(rec, default=gt.jsonable) + '\n')
        tmp.rename(f)
        print(row['body_id'], 'pass' if rec['body_pass'] else 'fail', rec['walks_passing'],
              [(w['reference']['subject_code'], w.get('fell_at_s'), ','.join(w.get('gate_failed') or [])) for w in rec['walks']],
              round(rec['wall_s']), flush=True)


if __name__ == '__main__':
    a = sys.argv
    main(a[1], a[2], a[3], a[4], a[5], a[6], int(a[7]), int(a[8]), int(a[9]), int(a[10]), a[11] if len(a) > 11 else None)

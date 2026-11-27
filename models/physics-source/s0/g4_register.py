"""Judge a finished G4 generation run (g4_generate.py) by the rules of PROTOCOL.md 7.7 as written down in
G4-GENERATION-PLAN.json before the run: body rule (at least 2 of 3 walks pass), the count of passing bodies, the
coverage of every factor range by the passing bodies, and the corpus-level criteria (gate_apply_p12.corpus) over the
passing walks of passing bodies. Simulated values only; NumPy only.

Usage: python -I g4_register.py <ALLOCATION.json> <GATE-THRESHOLDS-P12.json> <run dir> <first index> <last index> <out json>
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate_apply_p12 as gp  # noqa: E402

CRITERIA = ('no_fall', 'speed', 'cadence', 'peak_force', 'stance_time', 'double_support', 'flight', 'closure',
            'tracking_residual', 'error')
MIN_BODIES = 128
MIN_COVERAGE = 0.80


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(alloc_p, gate_p, run_dir, first, last, out_p):
    alloc = json.loads(Path(alloc_p).read_text())['bodies']
    factors, table = alloc['factors'], alloc['table']
    G = json.loads(Path(gate_p).read_text())
    run = Path(run_dir)
    recs, missing = [], []
    for i in range(first, last + 1):
        f = run / 'bodies' / f'B{i:04d}.json'
        if f.exists():
            recs.append(json.loads(f.read_text()))
        else:
            missing.append(f'B{i:04d}')
    assert len({r['gate_sha256'] for r in recs}) == 1 and recs[0]['gate_sha256'] == sha(gate_p)
    walks = [w for r in recs for w in r['walks']]
    passing = [r for r in recs if r['body_pass']]
    pass_ids = [r['body_id'] for r in passing]

    def rows_of(body_recs, need_body_pass):
        X, O = [], []
        for r in body_recs:
            if need_body_pass and not r['body_pass']:
                continue
            for w in r['walks']:
                if w['gate_pass']:
                    z = np.load(run / 'rows' / f"{r['body_id']}-w{w['w']}.npz")
                    X.append(z['X'])
                    O.append(z['O'])
        return X, O

    corp = gp.corpus(*rows_of(recs, True), G)
    corp_all = gp.corpus(*rows_of(recs, False), G)
    U = np.array([table[int(b[1:])]['u'] for b in pass_ids]) if pass_ids else np.zeros((0, len(factors)))
    cover = {}
    for j, name in enumerate(factors):
        span = float(U[:, j].max() - U[:, j].min()) if len(U) else 0.0
        cover[name] = {'smallest_u': float(U[:, j].min()) if len(U) else None, 'largest_u': float(U[:, j].max()) if len(U) else None,
                       'share_of_range': span, 'ok': span >= MIN_COVERAGE}
    rules = {'passing_bodies_at_least_128': len(pass_ids) >= MIN_BODIES,
             'coverage_at_least_80_percent_of_every_factor_range': all(c['ok'] for c in cover.values()),
             'corpus_criteria': bool(corp['pass'])}
    full = [w for w in walks if 'fell_at_s' in w and w['fell_at_s'] is None]
    wall = [w['wall_s'] for w in walks if 'wall_s' in w]

    def med(key, sub=None):
        v = [w['gate_numbers'][key] if sub is None else w['gate_numbers'][key][sub] for w in full
             if w['gate_numbers'].get(key) is not None]
        return float(np.median(v)) if v else None

    out = {'schema': 'physics-source-s0-g4-generation-result', 'generator': 'G4', 'kind': 'simulated, reference-tracking',
           'bodies': f'B{first:04d}-B{last:04d}', 'bodies_run': len(recs), 'bodies_without_record': missing,
           'setting': sorted({r['setting'] for r in recs}), 'setting_sha256': sorted({r['setting_sha256'] for r in recs}),
           'gate_sha256': recs[0]['gate_sha256'], 'allocation_sha256': sha(alloc_p), 'judge': 'gate_apply_p12.per_walk',
           'code_sha256': recs[0]['code_sha256'], 'code_sha256_same_for_every_body': len({json.dumps(r['code_sha256'], sort_keys=True) for r in recs}) == 1,
           'reference_pool_walks': recs[0]['reference_pool_walks'], 'mujoco': recs[0]['mujoco'],
           'walks': len(walks), 'walks_lasting_12_s': len(full), 'walks_passing': int(sum(w['gate_pass'] for w in walks)),
           'bodies_by_passing_walks': {str(k): v for k, v in sorted(Counter(r['walks_passing'] for r in recs).items())},
           'bodies_passing': len(pass_ids), 'passing': pass_ids,
           'failed_criteria_counts_over_all_walks': {c: int(sum(c in (w.get('gate_failed') or []) for w in walks)) for c in CRITERIA},
           'failed_criteria_counts_over_walks_lasting_12_s': {c: int(sum(c in (w.get('gate_failed') or []) for w in full)) for c in CRITERIA},
           'only_failed_criterion_counts': {k: v for k, v in sorted(Counter((w['gate_failed'] or ['none'])[0] for w in walks if len(w.get('gate_failed') or []) == 1).items())},
           'medians_over_walks_lasting_12_s': {'stance_peak_median_bw': med('stance_peak_bw', 'median'), 'stance_peak_p99_bw': med('stance_peak_bw', 'p99'),
                                               'speed_m_s': med('speed_m_s'), 'cadence_steps_min': med('cadence_steps_min'),
                                               'double_support_median': med('double_support_median'), 'residual_force_rms_bw': med('residual_force_rms_bw')},
           'distinct_reference_people_among_passing_walks': len({w['reference']['subject_code'] for w in walks if w['gate_pass']}),
           'coverage': cover, 'corpus_over_passing_walks_of_passing_bodies': corp, 'corpus_over_all_passing_walks_reported_only': corp_all,
           'rules': rules, 'g4_passes': bool(all(rules.values())),
           'timing': {'walk_wall_s_sum': float(np.sum(wall)), 'walk_wall_s_median': float(np.median(wall)) if wall else None,
                      'body_wall_s_sum': float(sum(r['wall_s'] for r in recs)), 'body_wall_s_median': float(np.median([r['wall_s'] for r in recs])),
                      'first_finished_utc': min(r['finished_utc'] for r in recs), 'last_finished_utc': max(r['finished_utc'] for r in recs)},
           'failure_register': [{'body': r['body_id'], 'walks_passing': r['walks_passing'],
                                 'walks': [{'w': w['w'], 'reference': f"{w['reference']['subject_code']}_{w['reference']['author_trial_index']}",
                                            'fell_at_s': w.get('fell_at_s'), 'failed': w.get('gate_failed') or [],
                                            **({'error': w['error']} if 'error' in w else {})} for w in r['walks']]}
                                for r in recs if not r['body_pass']]}
    Path(out_p).write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k not in ('failure_register', 'passing', 'code_sha256')}, indent=1))


if __name__ == '__main__':
    a = sys.argv
    main(a[1], a[2], a[3], int(a[4]), int(a[5]), a[6])

"""G1-cal, the one proper try (PROTOCOL.md 7.5; LEAD-DECISIONS.json decision 2). Environment B, simulation only.

The early G1-cal run of part 0e (g1cal_search.py) does not count as the protocol's G1-cal try: its objective subtracted
gate penalties that did not depend on how long the walker lasted, so a walker that fell before two stances were
complete could score higher than one that walked longer with hard landings. This file runs the same search with a
corrected objective that never rewards a shorter rollout. The gate targets come from the frozen plates 1-2 thresholds
(GATE-THRESHOLDS-P12.json: fixed literature values and the training-people stance-time range); no measured walk is read.

Rules fixed before the run (everything else exactly as g1_search.py: nominal body, target speed 1.25 m/s, shipped
start, population 24, three-mapping pilot of 20 generations, 6,000 nominal rollouts in total, restart rule, seed):
- A rollout lasts t_s seconds (a multiple of the 10 ms control step, at most 12 s).
- Quality Q in [0, 1]:  Q = 1 - (C_V x r_v + C_A x r_a + C_G x P_g) / (C_V + C_A + C_G), with C_V = C_A = 0.4 (the G1
  weights), C_G = 0.8, r_v and r_a the time means of the G1 speed and effort penalty rates (each in [0, 1]), and
  P_g = (min(P_peak, 1) + P_stance + min(P_ds, 1)) / 3 with the three gate penalties of g1cal_search.penalties
  (median stance peak outside 1.00-1.30 BW plus the excess of the 99th percentile over 1.50 BW; share of stances
  outside the frozen stance-time range; distance of the median double support from 15-30% of the stride, over 0.15).
  A rollout with fewer than 2 complete stances has P_g = 1. A rollout of zero length has Q = 0.
- Objective:  J = t_s + EPS x Q  with EPS = 0.009 s, less than one control step. For two rollouts with t_a > t_b:
  J_a >= t_a >= t_b + 0.01 > t_b + EPS >= J_b. So a rollout that lasts longer always scores higher, whatever its
  penalties; speed, effort and the gate targets rank rollouts of equal length, in particular all that last 12 s.
- Pass rule for the nominal body: the best rollout lasts 12 s and its recorded walk passes the per-walk gate
  (gate_apply_p12.per_walk plus the external-force check of gate_judge.py). Only then do bodies B0000-B0127 follow
  with 1,200 rollouts each, started from the nearest solved body (protocol); otherwise G1-cal stops after the nominal
  body and has failed.

Usage: python -I g1cal2_search.py search <GATE-THRESHOLDS-P12.json> <out dir> <cpu list>
       python -I g1cal2_search.py judge <GATE-THRESHOLDS-P12.json> <LAB-FACTS.json> <out dir> <out json>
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
import g1_reflex as g1  # noqa: E402
import g1_search as gs  # noqa: E402
import g1cal_search as gc  # noqa: E402

C_G = 0.8
EPS = 0.009


def quality(t_s, pen_v, pen_a, pp, ps, pd):
    if t_s <= 0:
        return 0.0, 1.0
    p_g = (min(pp, 1.0) + ps + min(pd, 1.0)) / 3.0
    q = 1.0 - (g1.C_V * pen_v / t_s + g1.C_A * pen_a / t_s + C_G * p_g) / (g1.C_V + g1.C_A + C_G)
    return float(min(max(q, 0.0), 1.0)), float(p_g)


def rollout_cal2(w, params, v_target):
    r = gc.rollout_cal(w, params, v_target)      # same simulation and penalties; only the objective changes
    q, p_g = quality(r['t_s'], r['pen_speed'], r['pen_effort'], r['P_peak'], r['P_stance'], r['P_ds'])
    r['J_part0e_not_used'] = r['J']
    r['Q'], r['P_g'] = q, p_g
    r['J'] = r['t_s'] + EPS * q
    return r


def _eval_cal2(task):
    body, mapping, params, v = task
    k = (body, mapping)
    if k not in gs._W['walkers']:
        gs._W['walkers'][k] = g1.Walker(gs._W['models'][body][0], gs._W['LocoCtrl'], mapping)
    t0 = time.perf_counter()
    r = rollout_cal2(gs._W['walkers'][k], params, v)
    r['wall_s'] = time.perf_counter() - t0
    return r


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def search(gate_p, out, cpus):
    assert os.environ.get('OMP_NUM_THREADS') == '1'
    gc.GATE = json.loads(Path(gate_p).read_text())
    assert gc.GATE.get('schema') == 'physics-source-gate-thresholds-p12-v1'
    gs._eval = _eval_cal2
    gs.run_nominal(out, gs.parse_cpus(cpus), planar=False)
    s = json.loads((out / 'SUMMARY.json').read_text())
    s['what'] = ('G1-cal nominal-body CMA-ES search, the one proper try: rollout length first, then speed, effort and the '
                 'realism-gate targets among rollouts of equal length (simulation only)')
    s['objective_corrected'] = {'J': 't_s + EPS x Q', 'EPS_s': EPS, 'C_V': g1.C_V, 'C_A': g1.C_A, 'C_G': C_G,
                                'gate_thresholds_p12_sha256': sha(gate_p),
                                'code_sha256': {f: sha(HERE / f) for f in ('g1cal2_search.py', 'g1cal_search.py')}}
    (out / 'SUMMARY.json').write_text(json.dumps(s, indent=1, default=gs.jsonable) + '\n')


def judge(gate_p, facts_p, out, out_p):
    import body_scaling as bs
    import gate_apply_p12 as gp
    import g1_walk as gw
    G = json.loads(Path(gate_p).read_text())
    facts = json.loads(Path(facts_p).read_text())
    s = json.loads((out / 'SUMMARY.json').read_text())
    nom = bs.Nominal()
    LocoCtrl, _ = g1.load_reflex(gs.REFLEX_SRC)
    m, _, _ = bs.build(nom.unit_row(), nom)
    w = g1.Walker(m, LocoCtrl, s['chosen_mapping'])
    raw = gw.record_walk(w, np.asarray(s['best_params']), gs.V_NOMINAL)
    pw = gp.per_walk(raw, G)
    if 'extra_P' in raw:
        u = gw.walk_numbers(raw).get('unexplained_force_rms_bw')
        if u is not None:
            tot = float(np.sqrt(u['forward'] ** 2 + u['lateral'] ** 2 + u['vertical'] ** 2))
            ok = tot <= G['per_walk']['tracking_residual_rms_max_bw']
            pw['unexplained_force_rms_bw'] = u
            pw['criteria']['external_force'] = bool(ok)
            if not ok:
                pw['failed'] = sorted(set(pw.get('failed', []) + ['external_force']))
            pw['pass'] = bool(pw['pass'] and ok)
    best = s['best_rollout'] or {}
    lasted = bool(best.get('t_s', 0) >= g1.HORIZON_S and not best.get('fell', True))
    res = {'schema': 'physics-source-s0-g1cal-proper-try', 'generator': 'G1-cal', 'kind': 'simulated, generated, calibrated',
           'body': 'NOMINAL (unit factors)', 'gate_sha256': sha(gate_p), 'judge': 'gate_apply_p12.per_walk',
           'rollouts_spent': s['rollouts_spent'], 'cap': s['cap'], 'pop': s['pop'], 'chosen_mapping': s['chosen_mapping'],
           'pilot_best_J': s['pilot_best_J'], 'restarts': s['restarts'], 'best_J': s['best_J'],
           'best_rollout': best, 'reevaluation_equal': s['reevaluation_equal'], 'objective_corrected': s['objective_corrected'],
           'best_rollout_lasts_12_s': lasted, 'recorded_walk_s': len(raw['foot_fz_pre']) * 0.001,
           'per_walk_gate': pw, 'nominal_body_passes': bool(lasted and pw['pass']),
           'table_bodies_run': 0, 'rollout_core_s': s['rollout_core_s'], 'wall_s': s['wall_s'], 'cpus': s['cpus'],
           'code_sha256': {**s['code_sha256'], **s['objective_corrected']['code_sha256']}}
    Path(out_p).write_text(json.dumps(res, indent=1, default=gs.jsonable) + '\n')
    print(json.dumps({k: v for k, v in res.items() if k not in ('code_sha256',)}, indent=1, default=gs.jsonable)[:3000])


if __name__ == '__main__':
    if sys.argv[1] == 'search':
        search(sys.argv[2], Path(sys.argv[3]), sys.argv[4])
    else:
        judge(sys.argv[2], sys.argv[3], Path(sys.argv[4]), sys.argv[5])

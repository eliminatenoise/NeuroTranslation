"""G1-cal (PROTOCOL.md 7.5): the G1 reflex search with the realism gate's literature and envelope targets added as
penalties to the G1 objective. Environment B, simulation only; the targets come from the frozen GATE-THRESHOLDS.json
(training-people envelope and fixed literature values); no measured walk is read here.

Run once in S0 part 0e. At that time no clean generator passes: G1 does not walk (part 0c) and G4 has produced no
passing body (part 0e). The protocol runs G1-cal "only if neither G4 nor G1 passes"; if G4 later passes, this result
is reported and not used.

Rules fixed before the run (everything else exactly as g1_search.py: nominal body, target speed 1.25 m/s, shipped
start, population 24, three-mapping pilot of 20 generations, 6,000 nominal rollouts in total, restart rule):
- Each rollout also samples the per-foot vertical load (the controller's foot and toe touch sensors) at every 10 ms
  control step. Stances are complete loaded runs (>= 20 N) after the first 2 s, or after 0.5 s if the walker falls
  before 4 s.
- J_cal = J_G1 - C x (P_peak + P_stance + P_ds), C = 2 (s of survival per penalty unit), with
  P_peak = distance of the median stance peak / BW from [1.00, 1.30] plus the excess of the 99th percentile over 1.50,
  P_stance = share of stances outside the frozen stance-time bounds,
  P_ds = distance of the median double-support share of the stride from [0.15, 0.30], divided by 0.15;
  a rollout with fewer than 2 stances gets P_peak = P_stance = P_ds = 1.
- If the nominal body walks 12 s and passes the per-walk gate, bodies B0000-B0127 follow with 1,200 rollouts each,
  warm-started from the nearest solved body (protocol); otherwise G1-cal stops after the nominal body.

Usage: python -I g1cal_search.py <GATE-THRESHOLDS.json> <out dir> <cpu list>
"""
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

C_CAL = 2.0
LOADED_N = 20.0
GATE = None


def segments(mask):
    mm = np.concatenate(([False], mask, [False]))
    dd = np.diff(mm.astype(np.int8))
    return list(zip(np.flatnonzero(dd == 1), np.flatnonzero(dd == -1)))


def penalties(loads, bw, fell_early):
    """loads: (steps, 2) per-foot vertical load at 10 ms. Returns (P_peak, P_stance, P_ds, numbers)."""
    pw = GATE['per_walk']
    i0 = int((0.5 if fell_early else 2.0) / g1.CTRL_DT)
    f = loads[i0:]
    loaded = f >= LOADED_N
    peaks, durs, strikes = [], [], []
    for side in range(2):
        for a, b in segments(loaded[:, side]):
            if a == 0 or b == len(f):
                continue
            peaks.append(f[a:b, side].max() / bw)
            durs.append((b - a) * g1.CTRL_DT)
            strikes.append((a, side))
    if len(peaks) < 2:
        return 1.0, 1.0, 1.0, {'stances': len(peaks)}
    lo, hi = pw['peak_foot_force_bw']['median']
    med = float(np.median(peaks))
    p_peak = max(0.0, lo - med) + max(0.0, med - hi) + max(0.0, float(np.percentile(peaks, 99)) - pw['peak_foot_force_bw']['p99_max'])
    slo, shi = pw['stance_time_s']['low'], pw['stance_time_s']['high']
    p_st = float(np.mean([not (slo <= t <= shi) for t in durs]))
    strikes.sort()
    ds = []
    for side in range(2):
        st = [a for a, s_ in strikes if s_ == side]
        for a, b in zip(st[:-1], st[1:]):
            ds.append(float(np.mean(loaded[a:b].all(axis=1))))
    if ds:
        dlo, dhi = pw['double_support_fraction_of_stride']
        dm = float(np.median(ds))
        p_ds = (max(0.0, dlo - dm) + max(0.0, dm - dhi)) / 0.15
    else:
        p_ds, dm = 1.0, None
    return p_peak, p_st, p_ds, {'stances': len(peaks), 'peak_median_bw': med, 'stance_median_s': float(np.median(durs)),
                                'double_support_median': dm}


def rollout_cal(w, params, v_target, horizon_s=g1.HORIZON_S):
    w.reset(params, v_target)
    n = int(round(horizon_s / g1.CTRL_DT))
    win = int(round(g1.SPEED_WINDOW_S / g1.CTRL_DT))
    pos = np.empty(n + 1)
    pos[0] = w.pelvis_forward()
    loads = np.zeros((n, 2))
    pen_v = pen_a = effort = 0.0
    k_done, fell = n, False
    sd = w.d.sensordata
    for k in range(n):
        w.control_step()
        if not np.all(np.isfinite(w.d.qpos)):
            k_done, fell = k, True
            break
        loads[k] = [sd[w.sens['l_foot']] + sd[w.sens['l_toes']], sd[w.sens['r_foot']] + sd[w.sens['r_toes']]]
        pos[k + 1] = w.pelvis_forward()
        j0 = max(0, k + 1 - win)
        v = (pos[k + 1] - pos[j0]) / ((k + 1 - j0) * g1.CTRL_DT)
        a3 = float(np.mean(w.d.act ** 3))
        effort += a3 * g1.CTRL_DT
        pen_v += min(abs(v - v_target) / v_target, 1.0) * g1.CTRL_DT
        pen_a += min(a3 / g1.A_REF, 1.0) * g1.CTRL_DT
        if w.fallen():
            k_done, fell = k + 1, True
            break
    t_s = k_done * g1.CTRL_DT
    bw = float(w.m.body_mass.sum()) * 9.81
    pp, ps, pd, nums = penalties(loads[:k_done], bw, fell and t_s < 4.0)
    J0 = t_s - g1.C_V * pen_v - g1.C_A * pen_a
    J = J0 - C_CAL * (pp + ps + pd)
    dist = float(pos[k_done] - pos[0]) if k_done > 0 else 0.0
    return {'J': J, 'J_g1': J0, 't_s': t_s, 'fell': fell, 'pen_speed': pen_v, 'pen_effort': pen_a, 'P_peak': pp,
            'P_stance': ps, 'P_ds': pd, 'effort_int_a3': effort, 'distance_m': dist,
            'mean_speed_m_s': dist / t_s if t_s > 0 else 0.0, **{f'gate_{k}': v for k, v in nums.items()}}


def _eval_cal(task):
    body, mapping, params, v = task
    k = (body, mapping)
    if k not in gs._W['walkers']:
        gs._W['walkers'][k] = g1.Walker(gs._W['models'][body][0], gs._W['LocoCtrl'], mapping)
    t0 = time.perf_counter()
    r = rollout_cal(gs._W['walkers'][k], params, v)
    r['wall_s'] = time.perf_counter() - t0
    return r


if __name__ == '__main__':
    assert os.environ.get('OMP_NUM_THREADS') == '1'
    GATE = json.loads(Path(sys.argv[1]).read_text())
    gs._eval = _eval_cal
    out = Path(sys.argv[2])
    gs.run_nominal(out, gs.parse_cpus(sys.argv[3]), planar=False)
    s = json.loads((out / 'SUMMARY.json').read_text())
    s['what'] = 'G1-cal nominal-body CMA-ES search: G1 objective plus realism-gate penalties (simulation only, no measured-data term beyond the frozen gate targets)'
    s['calibration'] = {'C_CAL': C_CAL, 'gate_thresholds_sha256': __import__('hashlib').sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),
                        'code_sha256': g1.sha256(Path(__file__))}
    (out / 'SUMMARY.json').write_text(json.dumps(s, indent=1, default=gs.jsonable) + '\n')

"""G4 engineering, second search: CMA-ES over tracking-controller settings of g4c_control.TrackerWB on the nominal body
(environment B, simulation only), started from a hand-set point. Each candidate runs the training-people reference
walks given (contact-consistent retargeting) for the horizon.

Objective (no measured force and no gate threshold; the reference kinematics are the only measured input):
J = S - 2 R - 0.002 E - 0.5 C - 0.5 A
  S  mean survival / horizon
  R  mean max(0, root residual force RMS / body weight - 0.04)   (the protocol's 5% limit less a margin)
  E  mean median joint tracking error in degrees
  C  mean disagreement of the count of loaded runs of each foot (floor force at or above 20 N, the gate's definition
     of loaded) with the count of reference stance phases, from 2 s to the end of the walk, as a fraction of the
     reference count, at most 2
  A  mean RMS difference, in units of g, between the vertical acceleration of the centre of mass the floor forces give
     (total vertical foot force / body weight - 1) and the one the reference kinematics give, both as 30 ms moving
     averages, from 2 s to the end of the walk
The plates 1-2 gate is applied to every walk and logged beside the objective; it is not part of the objective.
Workers take single CPUs through the shared slot folder (NS_CPU_SLOTS, one flock per CPU) and pin themselves.

Usage: python -I g4c_search2.py <refs dir> <gate thresholds json> <out dir> <cpu list e.g. 16-23> <generations> <base design> [keys ...]
Environment: G4C_X0 (JSON of start values by name), G4C_FIXED (JSON tracker settings held fixed), G4C_REF_KW (JSON),
G4C_SIGMA, G4C_POP, G4C_SEED, G4C_HORIZON.
"""
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g4c_search as s1  # noqa: E402

RES_TARGET = 0.04
LOADED_N = 20.0
PARAMS = [  # name, lo, hi, log
    ('f_joint', 4.5, 8.0, False),
    ('lambda_act', 0.02, 0.3, True),
    ('lambda_dact', 0.01, 0.2, True),
    ('lambda_res', 1.0, 20.0, True),
    ('lambda_dres', 0.1, 5.0, True),
    ('w_root_t', 3.0, 16.0, True),
    ('w_root_r', 2.0, 12.0, True),
    ('f_root_xy', 0.3, 1.5, True),
    ('f_root_z', 0.8, 3.0, True),
    ('f_root_rot', 0.8, 3.0, True),
    ('cp', 0.3, 1.5, False),
    ('cv', 0.05, 0.35, False),
    ('az_up_g', 0.05, 0.5, False),
    ('toeoff_lift_m', 0.0, 0.03, False),
    ('wj_ankle', 0.3, 1.2, True),
    ('wj_subtalar', 0.1, 0.6, True),
    ('wj_mtp', 0.03, 0.3, True),
    ('wj_hiprot', 0.1, 0.6, True),
    ('plant_after_swing', 0.6, 0.98, False),
    ('fb_ramp', 0.2, 0.9, False),
]
_W = s1._W


def decode(u):
    u = np.clip(u, 0.0, 1.0)
    out = {}
    for (nm, lo, hi, lg), v in zip(PARAMS, u):
        out[nm] = float(np.exp(np.log(lo) + v * (np.log(hi) - np.log(lo)))) if lg else float(lo + v * (hi - lo))
    return out


def encode(vals):
    u = []
    for nm, lo, hi, lg in PARAMS:
        v = float(vals[nm])
        u.append((np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)) if lg else (v - lo) / (hi - lo))
    return np.clip(np.array(u), 0.0, 1.0)


def _init(cpus, refs_dir, keys, horizon, cache_dir, ref_kw, gate_p):
    import fcntl
    if 'lock' not in _W:
        d = os.environ['NS_CPU_SLOTS']
        while 'lock' not in _W:
            for c in cpus:
                h = open(os.path.join(d, f'cpu-{c:02d}.lock'), 'a+')
                try:
                    fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    h.close()
                    continue
                h.seek(0)
                h.truncate()
                h.write(f'{os.getpid()} {time.time():.0f} physics-source-g4c\n')
                h.flush()
                os.sched_setaffinity(0, {c})
                _W['lock'] = h
                _W['cpu'] = c
                break
            else:
                time.sleep(2.0)
    import body_scaling as bs
    import g4_reference as gr
    import g4_track as gt
    import g4c_control as gc
    import g4c_track as ct
    nom = bs.Nominal()
    gt.set_nominal(nom)
    row = nom.unit_row()
    row.update({'stature_m': 1.70, 'speed_factor': 1.0})
    m, _, _ = bs.build(row, nom)
    kin = gr.Kin(m)
    brs, sched = {}, {}
    for key in keys:
        ref = gt.load_ref(Path(refs_dir) / f'REF-{key}.npz')
        brs[key], _ = ct.make_reference(m, kin, ref, row, horizon_s=horizon, cache=os.path.join(cache_dir, f'NOMINAL-{key}.pkl'),
                                        report=False, **ref_kw)
        rk = gc.TrackerWB(m, kin, brs[key]).rk
        az = np.gradient(np.gradient(np.asarray(rk.com)[:, 2], ct.CTRL_DT), ct.CTRL_DT) / 9.81
        sched[key] = {'stance': {s: np.asarray(rk.stance[s], bool) for s in 'rl'}, 'az_g': az}
    _W.update(m=m, kin=kin, brs=brs, horizon=horizon, sched=sched, G=json.loads(Path(gate_p).read_text()))


def schedule_terms(raw, sc, bw):
    """Count disagreement C and vertical acceleration error A of one walk (see the module text)."""
    fz = np.asarray(raw['foot_fz_pre'], float)  # columns: left, right
    n = len(fz)
    if n <= 2100:
        return 2.0, 1.0
    k1 = n // 10
    runs = ref = 0
    dis = 0
    for col, s in ((0, 'l'), (1, 'r')):
        on = fz[2000:, col] >= LOADED_N
        n_run = int(np.sum(on[1:] & ~on[:-1]))
        st = sc['stance'][s][200:k1]
        n_ref = int(np.sum(st[1:] & ~st[:-1]))
        dis += abs(n_run - n_ref)
        ref += n_ref
    c = min(2.0, dis / max(ref, 1))
    tot = fz.sum(axis=1) / bw - 1.0
    ker = np.ones(30) / 30.0
    sim = np.convolve(tot, ker, mode='same')[2000:n:10]
    rf = np.convolve(np.repeat(sc['az_g'], 10)[:n], ker, mode='same')[2000:n:10]
    a = float(np.sqrt(np.mean((sim - rf[:len(sim)]) ** 2)))
    return float(c), a


def evaluate(args):
    kw, tag = args
    import g4c_control as gc
    import g4c_track as ct
    import gate_apply_p12 as gp
    m, kin, brs, horizon = _W['m'], _W['kin'], _W['brs'], _W['horizon']
    bw = float(m.body_mass.sum()) * 9.81
    out = {}
    for key, br in brs.items():
        try:
            raw, info = ct.walk(m, kin, br, gc.TrackerWB, horizon_s=horizon, tracker_kw=kw)
            res = raw['ctrl_res_applied'][:, :3]
            surv = horizon if info['fell_at_s'] is None else info['fell_at_s']
            c, a = schedule_terms(raw, _W['sched'][key], bw)
            pw = gp.per_walk(raw, _W['G'])
            num = {k: pw.get(k) for k in ('speed_m_s', 'cadence_steps_min', 'stance_peak_bw', 'stance_time_s', 'double_support_median',
                                         'flight_fraction', 'residual_force_rms_bw')}
            out[key] = {'survival_s': float(surv), 'res_rms_bw': float(np.sqrt(np.mean(np.sum(res ** 2, axis=1))) / bw),
                        'err_med_deg': float(np.median(raw['ctrl_track_err_q_rms_deg'])), 'act_mean': float(np.mean(raw['ctrl_act_mean'])),
                        'count_disagreement': c, 'az_err_g': a, 'wall_s': info['wall_s'],
                        'gate_pass': bool(pw['pass']), 'gate_failed': pw.get('failed'), 'gate_numbers': num}
        except Exception as ex:  # a failed rollout scores as a fall at 0
            out[key] = {'survival_s': 0.0, 'res_rms_bw': 1.0, 'err_med_deg': 90.0, 'act_mean': 1.0, 'count_disagreement': 2.0,
                        'az_err_g': 1.0, 'gate_pass': False, 'gate_failed': ['error'], 'error': repr(ex)[:200]}
    v = list(out.values())
    J = float(np.mean([x['survival_s'] for x in v]) / horizon - 2.0 * np.mean([max(0.0, x['res_rms_bw'] - RES_TARGET) for x in v])
              - 0.002 * np.mean([x['err_med_deg'] for x in v]) - 0.5 * np.mean([x['count_disagreement'] for x in v])
              - 0.5 * np.mean([x['az_err_g'] for x in v]))
    return {'tag': tag, 'J': J, 'walks': out, 'cpu': _W['cpu']}


def main(refs_dir, gate_p, out_dir, cpu_spec, gens, base, keys):
    import g4c_control as gc
    from cmaes import CMAES
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cpus = []
    for part in cpu_spec.split(','):
        a, _, b = part.partition('-')
        cpus += list(range(int(a), int(b or a) + 1))
    assert all(16 <= c <= 31 for c in cpus)
    horizon = float(os.environ.get('G4C_HORIZON', '12'))
    ref_kw = json.loads(os.environ.get('G4C_REF_KW', '{}'))
    fixed = json.loads(os.environ.get('G4C_FIXED', '{}'))
    cache_dir = str(out_dir / 'refcache')
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    base_kw = dict(gc.DESIGNS[base][1])
    base_kw.update(fixed)
    x0 = encode(json.loads(os.environ['G4C_X0']))
    pop = int(os.environ.get('G4C_POP', str(2 * len(cpus))))
    es = CMAES(x0, float(os.environ.get('G4C_SIGMA', '0.12')), popsize=pop, seed=int(os.environ.get('G4C_SEED', '0')))
    (out_dir / 'setup.json').write_text(json.dumps({'refs_dir': Path(refs_dir).name, 'keys': keys, 'base_design': base, 'fixed': fixed,
                                                     'reference_kw': ref_kw, 'x0': decode(x0), 'params': PARAMS, 'popsize': pop,
                                                     'horizon_s': horizon, 'cpus': cpus, 'judge_logged': 'gate_apply_p12.per_walk'}, indent=1))
    log = open(out_dir / 'search.jsonl', 'a')
    ia = (cpus, refs_dir, keys, horizon, cache_dir, ref_kw, gate_p)
    pre = mp.get_context('fork').Process(target=_init, args=ia)  # builds the reference caches once
    pre.start()
    pre.join()
    assert pre.exitcode == 0
    with mp.get_context('fork').Pool(len(cpus), initializer=_init, initargs=ia) as pool:
        for g in range(int(gens)):
            X = es.ask()
            if g == 0:
                X[0] = x0.copy()  # the start point itself is the first candidate
            t0 = time.time()
            res = pool.map(evaluate, [(s1.to_kw(base_kw, decode(x)), f'g{g}-i{i}') for i, x in enumerate(X)], chunksize=1)
            f = [r['J'] for r in res]
            es.tell(X, f)
            for x, r in zip(X, res):
                log.write(json.dumps({'gen': g, 'u': np.clip(x, 0, 1).tolist(), 'params': decode(x), **r}) + '\n')
            log.flush()
            b = int(np.argmax(f))
            npass = [sum(1 for w in r['walks'].values() if w['gate_pass']) for r in res]
            print(f'gen {g} best {f[b]:.3f} ({res[b]["tag"]}) mean {np.mean(f):.3f} surv {[round(v["survival_s"], 1) for v in res[b]["walks"].values()]} '
                  f'C {[round(v["count_disagreement"], 2) for v in res[b]["walks"].values()]} A {[round(v["az_err_g"], 3) for v in res[b]["walks"].values()]} '
                  f'gate passes per candidate {npass} wall {time.time() - t0:.0f}s sigma {es.sigma:.3f}', flush=True)
            (out_dir / 'state.json').write_text(json.dumps({**es.state(), 'best_params': decode(es.best_x)}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7:] or ['SUBJ011_1', 'SUBJ062_1', 'SUBJ112_1'])

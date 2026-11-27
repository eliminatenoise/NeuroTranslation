"""G4 engineering: CMA-ES over tracking-controller settings of g4c_control.TrackerWB on the nominal body (environment B,
simulation only). Each candidate runs the training-people reference walks given (contact-consistent retargeting) for up
to the horizon. Objective (no measured force and no gate quantity; the reference kinematics are the only measured
input): J = mean survival / horizon - 2 x mean(max(0, root residual force RMS / body weight - RES_TARGET))
- 0.002 x mean median joint tracking error (deg). Workers take single CPUs through the shared slot folder
(NS_CPU_SLOTS, one flock per CPU) among the CPUs given, and pin themselves.

Usage: python -I g4c_search.py <refs dir> <out dir> <cpu list e.g. 16-23> <generations> <base design> [keys ...]
"""
import fcntl
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

RES_TARGET = 0.04
PARAMS = [  # name, lo, hi, log
    ('f_joint', 3.0, 9.0, False),
    ('lambda_act', 0.005, 0.5, True),
    ('lambda_res', 0.1, 50.0, True),
    ('lambda_dres', 0.001, 10.0, True),
    ('w_root_t', 0.3, 10.0, True),
    ('w_root_r', 0.3, 10.0, True),
    ('f_root_xy', 0.2, 3.0, True),
    ('f_root_z', 0.5, 4.0, True),
    ('f_root_rot', 1.0, 6.0, True),
    ('cp', 0.0, 1.0, False),
    ('cv', 0.0, 0.4, False),
    ('wj_ankle', 0.2, 1.5, True),
    ('wj_subtalar', 0.03, 0.6, True),
    ('wj_mtp', 0.01, 0.4, True),
    ('wj_hiprot', 0.1, 1.0, True),
]


def decode(u):
    u = np.clip(u, 0.0, 1.0)
    out = {}
    for (nm, lo, hi, lg), v in zip(PARAMS, u):
        out[nm] = float(np.exp(np.log(lo) + v * (np.log(hi) - np.log(lo)))) if lg else float(lo + v * (hi - lo))
    return out


def to_kw(base_kw, pv):
    kw = dict(base_kw)
    wj = dict(kw.get('w_joint_names') or {})
    for nm, v in pv.items():
        if nm.startswith('wj_'):
            wj[{'wj_ankle': 'ankle_angle', 'wj_subtalar': 'subtalar_angle', 'wj_mtp': 'mtp_angle', 'wj_hiprot': 'hip_rotation'}[nm]] = v
        else:
            kw[nm] = v
    kw['w_joint_names'] = wj
    return kw


_W = {}


def _init(cpus, refs_dir, keys, horizon, cache_dir):
    d = os.environ['NS_CPU_SLOTS']
    while True:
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
        if 'lock' in _W:
            break
        time.sleep(2.0)
    import body_scaling as bs
    import g4_reference as gr
    import g4_track as gt
    import g4c_track as ct
    nom = bs.Nominal()
    gt.set_nominal(nom)
    row = nom.unit_row()
    row.update({'stature_m': 1.70, 'speed_factor': 1.0})
    m, _, _ = bs.build(row, nom)
    kin = gr.Kin(m)
    brs = {}
    for key in keys:
        ref = gt.load_ref(Path(refs_dir) / f'REF-{key}.npz')
        brs[key], _ = ct.make_reference(m, kin, ref, row, horizon_s=horizon, cache=os.path.join(cache_dir, f'NOMINAL-{key}.pkl'), report=False)
    _W.update(m=m, kin=kin, brs=brs, horizon=horizon)


def evaluate(args):
    kw, tag = args
    import g4c_control as gc
    import g4c_track as ct
    m, kin, brs, horizon = _W['m'], _W['kin'], _W['brs'], _W['horizon']
    out = {}
    for key, br in brs.items():
        try:
            raw, info = ct.walk(m, kin, br, gc.TrackerWB, horizon_s=horizon, tracker_kw=kw)
            bw = float(m.body_mass.sum()) * 9.81
            res = raw['ctrl_res_applied'][:, :3] if 'ctrl_res_applied' in raw else np.zeros((1, 3))
            surv = horizon if info['fell_at_s'] is None else info['fell_at_s']
            err = raw['ctrl_track_err_q_rms_deg']
            out[key] = {'survival_s': float(surv), 'res_rms_bw': float(np.sqrt(np.mean(np.sum(res ** 2, axis=1))) / bw),
                        'err_med_deg': float(np.median(err)), 'act_mean': float(np.mean(raw['ctrl_act_mean'])), 'wall_s': info['wall_s']}
        except Exception as ex:  # a failed rollout scores as a fall at 0
            out[key] = {'survival_s': 0.0, 'res_rms_bw': 1.0, 'err_med_deg': 90.0, 'act_mean': 1.0, 'error': repr(ex)[:200]}
    s = np.mean([v['survival_s'] for v in out.values()]) / horizon
    pen = np.mean([max(0.0, v['res_rms_bw'] - RES_TARGET) for v in out.values()])
    err = np.mean([v['err_med_deg'] for v in out.values()])
    J = float(s - 2.0 * pen - 0.002 * err)
    return {'tag': tag, 'J': J, 'walks': out, 'cpu': _W['cpu']}


def main(refs_dir, out_dir, cpu_spec, gens, base, keys):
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
    cache_dir = os.environ.get('G4C_CACHE', str(out_dir / 'refcache'))
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    base_kw = dict(gc.DESIGNS[base][1])
    x0 = np.full(len(PARAMS), 0.5)
    if os.environ.get('G4C_X0'):
        x0 = np.asarray(json.loads(os.environ['G4C_X0']), float)
    es = CMAES(x0, 0.25, popsize=len(cpus), seed=int(os.environ.get('G4C_SEED', '0')))
    log = open(out_dir / 'search.jsonl', 'a')
    # build the reference caches once, in a child holding one slot, before the workers start (no write races)
    pre = mp.get_context('fork').Process(target=_init, args=(cpus, refs_dir, keys, horizon, cache_dir))
    pre.start()
    pre.join()
    assert pre.exitcode == 0
    with mp.get_context('fork').Pool(len(cpus), initializer=_init, initargs=(cpus, refs_dir, keys, horizon, cache_dir)) as pool:
        for g in range(int(gens)):
            X = es.ask()
            t0 = time.time()
            res = pool.map(evaluate, [(to_kw(base_kw, decode(x)), f'g{g}-i{i}') for i, x in enumerate(X)])
            f = [r['J'] for r in res]
            es.tell(X, f)
            for x, r in zip(X, res):
                log.write(json.dumps({'gen': g, 'u': np.clip(x, 0, 1).tolist(), 'params': decode(x), **r}) + '\n')
            log.flush()
            b = int(np.argmax(f))
            print(f'gen {g} best {f[b]:.3f} mean {np.mean(f):.3f} surv {[round(v["survival_s"], 1) for v in res[b]["walks"].values()]} '
                  f'res {[round(v["res_rms_bw"], 3) for v in res[b]["walks"].values()]} wall {time.time() - t0:.0f}s sigma {es.sigma:.3f}', flush=True)
            (out_dir / 'state.json').write_text(json.dumps({**es.state(), 'best_params': decode(es.best_x)}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6:] or ['SUBJ011_1', 'SUBJ062_1', 'SUBJ112_1'])

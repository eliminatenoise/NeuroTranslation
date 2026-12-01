"""G4, second engineering attempt (lead decision 11): unattended search over tracking-controller settings on a fixed
list of development walks. Environment B. Simulated, reference-tracking values only.

Each candidate setting runs the same development walks (table bodies B0600 to B0663 with reference walks of the 18
known training people by the protocol's hash rule; any other table index is refused) for the horizon. CMA-ES, started
from a given setting.

Objective. No gate threshold and no measured force enters it; its only measured input is the reference kinematics, and
its only force scale is body mass x (g + the reference's own vertical acceleration of the centre of mass):
J = S - 0.5 C - P - M - 0.5 V - 0.002 E - 2 R
  S  survival / horizon
  C  contact chatter: the disagreement of the count of loaded runs of each foot with the count of reference stance
     phases, as a fraction of the reference count, at most 2, averaged over four load levels given as fractions of
     body weight (0.01, 0.02, 0.05, 0.10)
  P  landing and push-off force: for every reference stance phase of a foot, the largest vertical force of that foot in
     the window from 0.1 s before to 0.1 s after the phase, less the largest total vertical force the reference
     kinematics ask for anywhere in the stride (body mass x (g + reference vertical acceleration of the centre of mass,
     30 ms moving average)), in body weights, negative parts set to zero, averaged over the phases
  M  stance schedule: the share of time in which a foot's loaded flag (0.02 of body weight) differs from the reference
     stance flag, averaged over the two feet
  V  |mean forward speed - target speed| / target speed
  E  median joint tracking error in degrees
  R  root residual force, root mean square, in body weights
C, P, M and V are taken from 2 s to the end of the walk; a walk that ends before 3 s takes C = 2, P = 1, M = 1, V = 1.
The frozen plates 1-2 gate (gate_apply_p12.per_walk, unchanged) is applied to every walk and logged beside the
objective; it is not part of the objective.

Workers take single CPUs through the shared slot folder (NS_CPU_SLOTS, one flock per CPU) and pin themselves.

Usage: python -I g4d_search.py <ALLOCATION.json> <refs dir> <GATE-THRESHOLDS-P12.json> <start setting json> <out dir>
       <cpu list> <generations> <walks: 'B0603|SUBJ082_3,B0611|...' or 'bodies:603,611,...'>
Environment: NS_CPU_SLOTS, G4D_REFCACHE, G4D_HORIZON, G4D_SIGMA, G4D_POP, G4D_SEED, G4D_STOP_UTC (no generation is
started after this time, format 2026-11-28T19:00Z).
"""
import calendar
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g4d_dev as dv  # noqa: E402

LEVELS_BW = (0.01, 0.02, 0.05, 0.10)
PARAMS = [  # name, lo, hi, log
    ('f_joint', 4.0, 9.0, False),
    ('lambda_act', 0.02, 0.3, True),
    ('lambda_dact', 0.01, 0.2, True),
    ('lambda_res', 1.0, 20.0, True),
    ('lambda_dres', 0.05, 5.0, True),
    ('w_root_t', 2.0, 16.0, True),
    ('w_root_r', 1.5, 12.0, True),
    ('f_root_xy', 0.3, 1.5, True),
    ('f_root_z', 0.8, 4.0, True),
    ('f_root_rot', 0.8, 5.0, True),
    ('cp', 0.3, 2.0, False),
    ('cv', 0.0, 0.35, False),
    ('az_up_g', 0.05, 0.6, False),
    ('toeoff_lift_m', 0.0, 0.03, False),
    ('wj_ankle', 0.1, 1.2, True),
    ('wj_subtalar', 0.05, 0.6, True),
    ('wj_mtp', 0.02, 0.3, True),
    ('wj_hiprot', 0.1, 0.8, True),
    ('plant_after_swing', 0.5, 0.98, False),
    ('fb_ramp', 0.2, 0.9, False),
    ('swing_z_ki', 0.0, 60.0, False),
    ('unload_lift_bw', 0.0, 0.3, False),
    ('unload_lift_frac', 0.1, 0.4, False),
    ('land_soft_w', 0.1, 1.0, True),
    ('land_soft_pre_s', 0.0, 0.1, False),
    ('land_soft_post_s', 0.0, 0.15, False),
    ('ws_ankle', 1.0, 4.0, True),
    ('ws_mtp', 1.0, 8.0, True),
    ('plant_blend_s', 0.0, 0.1, False),
]
WJ = {'wj_ankle': 'ankle_angle', 'wj_subtalar': 'subtalar_angle', 'wj_mtp': 'mtp_angle', 'wj_hiprot': 'hip_rotation'}
WS = {'ws_ankle': 'ankle_angle', 'ws_mtp': 'mtp_angle'}
_W = dv._W


def decode(u):
    u = np.clip(u, 0.0, 1.0)
    out = {}
    for (nm, lo, hi, lg), v in zip(PARAMS, u):
        out[nm] = float(np.exp(np.log(lo) + v * (np.log(hi) - np.log(lo)))) if lg else float(lo + v * (hi - lo))
    return out


def encode(vals):
    u = []
    for nm, lo, hi, lg in PARAMS:
        v = min(max(vals[nm], lo), hi)
        u.append((np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)) if lg else (v - lo) / (hi - lo))
    return np.asarray(u, float)


def from_kw(kw):
    """Search values of a tracker setting (settings that are off take the neutral value of their range)."""
    wj = kw.get('w_joint_names') or {}
    ws = kw.get('w_swing_names') or {}
    neutral = {'swing_z_ki': 0.0, 'unload_lift_bw': 0.0, 'unload_lift_frac': 0.25, 'land_soft_w': 1.0, 'land_soft_pre_s': 0.0,
               'land_soft_post_s': 0.0, 'plant_blend_s': 0.0, 'toeoff_lift_m': 0.0}
    out = {}
    for nm, lo, hi, lg in PARAMS:
        if nm in WJ:
            out[nm] = wj.get(WJ[nm], 1.0)
        elif nm in WS:
            out[nm] = ws.get(WS[nm], 1.0)
        else:
            v = kw.get(nm)
            out[nm] = neutral.get(nm, lo) if v is None else v
    return out


def to_kw(base_kw, pv):
    kw = dict(base_kw)
    wj = dict(kw.get('w_joint_names') or {})
    ws = dict(kw.get('w_swing_names') or {})
    for nm, v in pv.items():
        if nm in WJ:
            wj[WJ[nm]] = v
        elif nm in WS:
            ws[WS[nm]] = v
        else:
            kw[nm] = v
    kw['w_joint_names'] = wj
    kw['w_swing_names'] = ws
    if kw.get('unload_lift_bw', 0.0) <= 0.0:
        kw['unload_lift_bw'] = None
    return kw


def _prepare(walks):
    """Bodies, references and reference schedules of the fixed walk list, once per worker."""
    import body_scaling as bs
    import g4_reference as gr
    import g4_track as gt
    import g4c_control as gc
    import g4c_track as ct
    W = {}
    for body, key in walks:
        row = dv.body_row(body)
        m, _, _ = bs.build(row, _W['nom'])
        kin = gr.Kin(m)
        ref = gt.load_ref(Path(_W['refs_dir']) / f'REF-{key}.npz')
        tag = hashlib.sha256(json.dumps([body, key, _W['ref_kw'], _W['ref_sha'], _W['horizon']], sort_keys=True).encode()).hexdigest()[:20]
        cache = os.path.join(_W['cache_dir'], f'{body}-{key}-{tag}.pkl')
        br, meta = ct.make_reference(m, kin, ref, row, horizon_s=_W['horizon'], cache=cache, report=False, **_W['ref_kw'])
        rk = gc.RefKin(m, br)
        az = np.gradient(np.gradient(rk.com[:, 2], gc.CTRL_DT), gc.CTRL_DT) / gc.G
        az = np.convolve(az, np.ones(3) / 3.0, mode='same')
        W[(body, key)] = {'m': m, 'kin': kin, 'br': br, 'stance': {s: np.asarray(rk.stance[s], bool) for s in 'rl'},
                          'f_ref_max_bw': float(1.0 + np.max(az[5:-5])), 'v_target': float(meta['target_speed_m_s'])}
    _W['walks'] = W


def _init(cpus, alloc_p, refs_dir, gate_p, setting, horizon, cache_dir, walks):
    dv._init(cpus, alloc_p, refs_dir, gate_p, setting, horizon, cache_dir, None)
    _prepare(walks)


def schedule_terms(raw, w, bw):
    """C, P, M and V of one walk (see the module text)."""
    fz = np.asarray(raw['foot_fz_pre'], float)  # columns: left, right
    n = len(fz)
    if n < 3000:
        return 2.0, 1.0, 1.0, 1.0
    k1 = n // 10
    c_levels, p_ex, mism = [], [], []
    for col, s in ((0, 'l'), (1, 'r')):
        st = w['stance'][s][:k1]
        on_ref = np.repeat(st, 10)[:n]
        starts = np.flatnonzero(st[1:] & ~st[:-1]) + 1
        ends = np.flatnonzero(~st[1:] & st[:-1]) + 1
        n_ref = int(np.sum(starts >= 200))
        for lv in LEVELS_BW:
            on = fz[2000:, col] >= lv * bw
            c_levels.append(min(2.0, abs(int(np.sum(on[1:] & ~on[:-1])) - n_ref) / max(n_ref, 1)))
        for a in starts[starts >= 200]:
            e = ends[ends > a]
            b = int(e[0]) if len(e) else k1
            seg = fz[max(a * 10 - 100, 0):min(b * 10 + 100, n), col]
            if len(seg):
                p_ex.append(max(0.0, float(seg.max()) / bw - w['f_ref_max_bw']))
        mism.append(float(np.mean((fz[2000:, col] >= 0.02 * bw) != on_ref[2000:])))
    px = np.asarray(raw['pelvis_xyz'], float)
    v = (px[n - 1, 0] - px[2000, 0]) / ((n - 1 - 2000) * 0.001)
    return float(np.mean(c_levels)), float(np.mean(p_ex)) if p_ex else 1.0, float(np.mean(mism)), min(1.0, abs(v - w['v_target']) / w['v_target'])


def evaluate(args):
    kw, tag = args
    import g4c_control as gc
    import g4c_track as ct
    import gate_apply_p12 as gp
    horizon = _W['horizon']
    out = {}
    for (body, key), w in _W['walks'].items():
        try:
            raw, info = ct.walk(w['m'], w['kin'], w['br'], gc.TrackerWB, horizon_s=horizon, tracker_kw=dict(kw))
            bw = float(raw['mass_kg']) * 9.81
            res = np.asarray(raw['ctrl_res_applied'], float)[:, :3]
            surv = horizon if info['fell_at_s'] is None else info['fell_at_s']
            c, p, mm, v = schedule_terms(raw, w, bw)
            pw = gp.per_walk(raw, _W['G'])
            out[f'{body}|{key}'] = {'survival_s': float(surv), 'C': c, 'P': p, 'M': mm, 'V': v,
                                    'E': float(np.median(raw['ctrl_track_err_q_rms_deg'])),
                                    'R': float(np.sqrt(np.mean(np.sum(res ** 2, axis=1))) / bw),
                                    'gate_pass': bool(pw['pass']), 'gate_failed': pw.get('failed'),
                                    'stance_peak_p99_bw': (pw.get('stance_peak_bw') or {}).get('p99')}
        except Exception as ex:  # a failed rollout scores as a fall at 0
            out[f'{body}|{key}'] = {'survival_s': 0.0, 'C': 2.0, 'P': 1.0, 'M': 1.0, 'V': 1.0, 'E': 90.0, 'R': 1.0, 'gate_pass': False,
                                    'gate_failed': ['error'], 'error': repr(ex)[:200]}
    v = list(out.values())
    mean = lambda k: float(np.mean([x[k] for x in v]))
    J = mean('survival_s') / horizon - 0.5 * mean('C') - mean('P') - mean('M') - 0.5 * mean('V') - 0.002 * mean('E') - 2.0 * mean('R')
    return {'tag': tag, 'J': J, 'terms': {k: mean(k) for k in ('C', 'P', 'M', 'V', 'E', 'R')}, 'survival_mean_s': mean('survival_s'),
            'gate_passing_walks': int(sum(x['gate_pass'] for x in v)), 'walks': out, 'cpu': _W['cpu']}


def main(alloc_p, refs_dir, gate_p, setting_p, out_dir, cpu_spec, gens, walks_spec):
    import g4_generate as gg
    from cmaes import CMAES
    setting = json.loads(Path(setting_p).read_text())
    cpus = dv.cpu_list(cpu_spec)
    assert all(16 <= c <= 23 for c in cpus)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    horizon = float(os.environ.get('G4D_HORIZON', '12'))
    if walks_spec.startswith('bodies:'):
        pool_refs = gg.reference_pool(refs_dir)
        walks = []
        for part in walks_spec[7:].split(','):
            b = f'B{int(part):04d}'
            walks += [(b, f'{s}_{t}') for s, t in gg.reference_assignment(b, pool_refs)]
    else:
        walks = [tuple(x.split('|')) for x in walks_spec.split(',')]
    walks = sorted(set(walks))
    assert all(dv.DEV_FIRST <= int(b[1:]) <= dv.DEV_LAST for b, _ in walks), 'development bodies B0600 to B0663 only'
    import g4c_designs as dz
    _, kw0, _ = dz.get(setting['design'])
    base_kw = {**kw0, **setting['tracker_kw']}
    x0 = encode(from_kw(base_kw))
    pop = int(os.environ.get('G4D_POP', str(2 * len(cpus))))
    es = CMAES(x0, float(os.environ.get('G4D_SIGMA', '0.15')), popsize=pop, seed=int(os.environ.get('G4D_SEED', '0')))
    stop = os.environ.get('G4D_STOP_UTC')
    stop_t = calendar.timegm(time.strptime(stop, '%Y-%m-%dT%H:%MZ')) if stop else None
    head = {'schema': 'physics-source-s0-g4d-search', 'kind': 'simulated, reference-tracking; development only', 'start_setting': setting,
            'walks': [f'{b}|{k}' for b, k in walks], 'horizon_s': horizon, 'popsize': pop, 'params': PARAMS, 'levels_bw': LEVELS_BW,
            'code_sha256': {f: dv.sha(HERE / f) for f in dv.CODE + ('g4d_search.py',) if (HERE / f).exists()}, 'gate_sha256': dv.sha(gate_p),
            'judge': 'gate_apply_p12.per_walk (logged, not in the objective)', 'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    (out_dir / 'search-head.json').write_text(json.dumps(head, indent=1) + '\n')
    log = open(out_dir / 'search.jsonl', 'a')
    ia = (cpus, alloc_p, refs_dir, gate_p, setting, horizon, os.environ.get('G4D_REFCACHE'), walks)
    # build the reference caches once, in one child holding one slot, before the workers start (no write races)
    pre = mp.get_context('fork').Process(target=_init, args=ia)
    pre.start()
    pre.join()
    assert pre.exitcode == 0
    best = (-1e9, None)
    with mp.get_context('fork').Pool(len(cpus), initializer=_init, initargs=ia) as pool:
        for g in range(int(gens)):
            if stop_t is not None and time.time() >= stop_t:
                print('stop time reached before generation', g, flush=True)
                break
            X = es.ask()
            if g == 0:
                X[0] = x0.copy()  # the start setting itself is the first candidate
            t0 = time.time()
            res = pool.map(evaluate, [(to_kw(base_kw, decode(x)), f'g{g}-i{i}') for i, x in enumerate(X)], chunksize=1)
            f = [r['J'] for r in res]
            es.tell(X, f)
            for x, r in zip(X, res):
                log.write(json.dumps({'gen': g, 'u': np.clip(x, 0, 1).tolist(), 'params': decode(x), **r}) + '\n')
            log.flush()
            b = int(np.argmax(f))
            if f[b] > best[0]:
                best = (f[b], {'gen': g, 'J': f[b], 'params': decode(X[b]), 'tracker_kw': to_kw(base_kw, decode(X[b])),
                               'terms': res[b]['terms'], 'gate_passing_walks': res[b]['gate_passing_walks']})
                (out_dir / 'best.json').write_text(json.dumps(best[1], indent=1) + '\n')
            print(f'gen {g} best {f[b]:.3f} mean {np.mean(f):.3f} surv {res[b]["survival_mean_s"]:.1f} terms '
                  f'{ {k: round(v, 3) for k, v in res[b]["terms"].items()} } gate-passing walks {res[b]["gate_passing_walks"]} of {len(walks)} '
                  f'(most in generation {max(r["gate_passing_walks"] for r in res)}) wall {time.time() - t0:.0f}s sigma {es.sigma:.3f}', flush=True)
            (out_dir / 'state.json').write_text(json.dumps({**es.state(), 'mean_params': decode(es.mean) if hasattr(es, 'mean') else None}, indent=1, default=float))


if __name__ == '__main__':
    main(*sys.argv[1:])

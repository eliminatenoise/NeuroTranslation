"""G4, second engineering attempt (lead decision 11): development runs of one controller setting. Environment B.
Simulated, reference-tracking values only.

Runs a list of walks, each one body on one reference walk of the 18 known training people, on single CPUs taken through
the shared slot folder, judges each with the frozen plates 1-2 gate (gate_apply_p12.per_walk, unchanged) and writes one
summary. The bodies are development material only: the nominal body, or table bodies B0600 to B0663 with their three
reference walks by the protocol's hash rule (g4_generate.reference_assignment). Any other table index is refused, so
this script cannot touch the confirmation bodies B0664 to B0727 or the prefix B0000 to B0599.

Counts are given twice: by the protocol's rule (a body passes with at least 2 of its 3 walks passing) and with a
repeated reference counted once (at least 2 passing walks on different reference walks).

Usage: python -I g4d_dev.py <ALLOCATION.json> <refs dir> <GATE-THRESHOLDS-P12.json> <setting json> <out dir> <cpu list>
       <label> <jobs> [note]
jobs: 'bodies:600-663' or 'bodies:600,604,611' or 'nominal:all' or 'nominal:SUBJ011_1,SUBJ062_1'
Environment: NS_CPU_SLOTS (slot folder), G4D_ATTEMPTS (attempt register to append one record to), G4D_REFCACHE (folder
for retargeted references, keyed by body, reference walk, reference settings and builder code), G4D_SAVE (folder for
compact per-walk arrays for diagnosis), G4D_HORIZON.
"""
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

DEV_FIRST, DEV_LAST = 600, 663
CODE = ('g4d_dev.py', 'g4c_track.py', 'g4c_reference.py', 'g4c_designs.py', 'g4c_control.py', 'g4_track.py', 'g4_reference.py',
        'g4_generate.py', 'gate_apply.py', 'gate_apply_p12.py', 'body_scaling.py', 'vlab_record.py')
LOADED_N = 20.0
_W = {}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cpu_list(text):
    cpus = []
    for part in text.split(','):
        a, _, b = part.partition('-')
        cpus += list(range(int(a), int(b or a) + 1))
    return cpus


def _init(cpus, alloc_p, refs_dir, gate_p, setting, horizon, cache_dir, save_dir):
    import fcntl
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
            h.write(f'{os.getpid()} {time.time():.0f} physics-source-g4d\n')
            h.flush()
            os.sched_setaffinity(0, {c})
            _W['lock'], _W['cpu'] = h, c
            break
        else:
            time.sleep(2.0)
    import body_scaling as bs
    import g4_track as gt
    import g4c_designs as dz
    nom = bs.Nominal()
    gt.set_nominal(nom)
    cls, kw0, ref_kw0 = dz.get(setting['design'])
    _W.update(nom=nom, table=json.loads(Path(alloc_p).read_text())['bodies']['table'], refs_dir=refs_dir,
              G=json.loads(Path(gate_p).read_text()), cls=cls, kw={**kw0, **setting['tracker_kw']},
              ref_kw={**ref_kw0, **setting['reference_kw']}, horizon=horizon, cache_dir=cache_dir, save_dir=save_dir,
              ref_sha=sha(HERE / 'g4c_reference.py')[:12], models={})


def body_row(body):
    if body == 'NOMINAL':
        row = _W['nom'].unit_row()
        row.update({'stature_m': 1.70, 'speed_factor': 1.0})
        return row
    i = int(body[1:])
    assert DEV_FIRST <= i <= DEV_LAST, 'development bodies only'
    row = _W['table'][i]
    assert row['body_id'] == body
    return row


def stance_list(fz, bw, i0=2000):
    """Complete loaded runs of each foot from 2 s on (the judge's definition): side, start, length, peak and its time."""
    out = []
    f = fz[i0:]
    for col in range(2):
        on = f[:, col] >= LOADED_N
        edges = np.flatnonzero(np.diff(on.astype(np.int8)))
        starts = [e + 1 for e in edges if not on[e]]
        ends = [e + 1 for e in edges if on[e]]
        for a in starts:
            b = next((e for e in ends if e > a), None)
            if b is None:
                continue
            seg = f[a:b, col]
            j = int(np.argmax(seg))
            out.append([col, int(a + i0), int(b - a), round(float(seg[j] / bw), 4), j])
    return sorted(out, key=lambda r: r[1])


def one_walk(job):
    body, key = job
    import body_scaling as bs
    import g4_reference as gr
    import g4_track as gt
    import g4c_track as ct
    import gate_apply_p12 as gp
    t0 = time.perf_counter()
    out = {'body': body, 'key': key, 'cpu': _W['cpu']}
    try:
        row = body_row(body)
        if body not in _W['models']:
            _W['models'].clear()
            m, _, _ = bs.build(row, _W['nom'])
            _W['models'][body] = (m, gr.Kin(m))
        m, kin = _W['models'][body]
        t1 = time.perf_counter()
        ref = gt.load_ref(Path(_W['refs_dir']) / f'REF-{key}.npz')
        cache = None
        if _W['cache_dir']:
            tag = hashlib.sha256(json.dumps([body, key, _W['ref_kw'], _W['ref_sha'], _W['horizon']], sort_keys=True).encode()).hexdigest()[:20]
            cache = os.path.join(_W['cache_dir'], f'{body}-{key}-{tag}.pkl')
        br, meta = ct.make_reference(m, kin, ref, row, horizon_s=_W['horizon'], cache=cache, report=False, **_W['ref_kw'])
        t2 = time.perf_counter()
        raw, info = ct.walk(m, kin, br, _W['cls'], horizon_s=_W['horizon'], tracker_kw=dict(_W['kw']))
        pw = gp.per_walk(raw, _W['G'])
        bw = float(raw['mass_kg']) * 9.81
        out.update({'fell_at_s': info['fell_at_s'], 'sim_s': info['sim_s'], 'wall_s': info['wall_s'], 'build_s': t1 - t0, 'ref_s': t2 - t1,
                    'track': {k: v for k, v in info.items() if k.startswith('track') or k == 'activation_mean'},
                    'target_speed_m_s': meta['target_speed_m_s'], 'stride_time_s': meta['stride_time_s'],
                    'speed_factor': float(row.get('speed_factor', 1.0)), 'mass_kg': float(raw['mass_kg']),
                    'gate_pass': bool(pw['pass']), 'gate_failed': pw.get('failed'),
                    'gate_numbers': {k: v for k, v in pw.items() if k not in ('criteria', 'failed', 'pass')},
                    'stances': stance_list(np.asarray(raw['foot_fz_pre'], float), bw)})
        if _W['save_dir']:
            import g4c_control as gc
            rk = gc.RefKin(m, br)
            keep = {'foot_fz_pre': np.asarray(raw['foot_fz_pre'], np.float32), 'pelvis_xyz': np.asarray(raw['pelvis_xyz'], np.float32)[::10],
                    'ref_stance_l': np.asarray(rk.stance['l'], bool), 'ref_stance_r': np.asarray(rk.stance['r'], bool),
                    'ref_com': np.asarray(rk.com, np.float32), 'ref_fpos_l': np.asarray(rk.fpos['l'], np.float32),
                    'ref_fpos_r': np.asarray(rk.fpos['r'], np.float32), 'ref_qpos': np.asarray(br.qpos, np.float32),
                    'mass_kg': np.float64(raw['mass_kg']), 'stride_time_s': np.float64(meta['stride_time_s'])}
            for k_, v_ in raw.items():
                if k_.startswith('ctrl_') or k_ in ('residual_qfrc', 'nonfoot_fz_pre'):
                    keep[k_] = np.asarray(v_, np.float32)
            Path(_W['save_dir']).mkdir(parents=True, exist_ok=True)
            np.savez_compressed(Path(_W['save_dir']) / f'{body}-{key}.npz', **keep)
    except Exception as e:  # a walk that cannot be built or simulated is a failed walk, with the reason kept
        out.update({'fell_at_s': 0.0, 'gate_pass': False, 'gate_failed': ['error'], 'error': f'{type(e).__name__}: {e}'[:400]})
    return out


def summarise(jobs_by_body, res):
    by = {(r['body'], r['key']): r for r in res}
    walks = [by[(b, k)] for b, ks in jobs_by_body.items() for k in ks]
    lasting = [w for w in walks if w.get('fell_at_s') is None and 'error' not in w]
    fails = {}
    for w in lasting:
        for c in w['gate_failed'] or []:
            fails[c] = fails.get(c, 0) + 1

    def med(f):
        v = [f(w) for w in lasting]
        v = [x for x in v if x is not None]
        return float(np.median(v)) if v else None

    g = lambda *ks: (lambda w: _get(w['gate_numbers'], ks))
    s = {'walks': len(walks), 'walks_lasting': len(lasting), 'walks_passing': int(sum(w['gate_pass'] for w in walks)),
         'failed_criteria_among_lasting': dict(sorted(fails.items(), key=lambda kv: -kv[1])),
         'lasting_failing_exactly_one': {c: int(sum(1 for w in lasting if (w['gate_failed'] or []) == [c])) for c in fails},
         'medians_over_lasting': {'stance_peak_median_bw': med(g('stance_peak_bw', 'median')), 'stance_peak_p99_bw': med(g('stance_peak_bw', 'p99')),
                                  'stance_time_median_s': med(g('stance_time_s', 'median')), 'speed_m_s': med(g('speed_m_s')),
                                  'cadence_steps_min': med(g('cadence_steps_min')), 'double_support': med(g('double_support_median')),
                                  'flight_fraction': med(g('flight_fraction')), 'residual_force_rms_bw': med(g('residual_force_rms_bw'))}}
    if any(b != 'NOMINAL' for b in jobs_by_body):
        n_rule = n_once = 0
        bodies = {}
        hist = {0: 0, 1: 0, 2: 0, 3: 0}
        for b, ks in jobs_by_body.items():
            p = [by[(b, k)]['gate_pass'] for k in ks]
            n = int(sum(p))
            nd = len({k for k, ok in zip(ks, p) if ok})
            hist[n] = hist.get(n, 0) + 1
            bodies[b] = {'references': ks, 'walks_passing': n, 'distinct_references_passing': nd}
            n_rule += n >= 2
            n_once += nd >= 2
        s.update({'bodies': len(jobs_by_body), 'bodies_passing_protocol_rule': int(n_rule),
                  'bodies_passing_repeated_reference_counted_once': int(n_once),
                  'bodies_by_passing_walks': hist, 'bodies_with_a_repeated_reference': int(sum(1 for ks in jobs_by_body.values() if len(set(ks)) < 3)),
                  'per_body': bodies})
        sf = sorted((w['speed_factor'], w.get('fell_at_s') is None, w['gate_pass']) for w in walks if 'speed_factor' in w)
        if len(sf) >= 3:
            n3 = len(sf) // 3
            s['by_speed_factor_third'] = [{'share_lasting': float(np.mean([x[1] for x in part])), 'share_passing': float(np.mean([x[2] for x in part]))}
                                          for part in (sf[:n3], sf[n3:2 * n3], sf[2 * n3:])]
    return s


def _get(d, ks):
    for k in ks:
        if d is None:
            return None
        d = d.get(k)
    return d


def main(alloc_p, refs_dir, gate_p, setting_p, out_dir, cpu_spec, label, jobs_spec, note=None):
    import g4_generate as gg
    setting = json.loads(Path(setting_p).read_text())
    cpus = cpu_list(cpu_spec)
    assert all(16 <= c <= 23 for c in cpus)
    horizon = float(os.environ.get('G4D_HORIZON', '12'))
    pool_refs = gg.reference_pool(refs_dir)
    kind, _, what = jobs_spec.partition(':')
    jobs_by_body = {}
    if kind == 'nominal':
        keys = [f'{s}_{t}' for s, t in pool_refs] if what == 'all' else what.split(',')
        jobs_by_body['NOMINAL'] = keys
    else:
        idx = []
        for part in what.split(','):
            a, _, b = part.partition('-')
            idx += list(range(int(a), int(b or a) + 1))
        assert all(DEV_FIRST <= i <= DEV_LAST for i in idx), 'development bodies B0600 to B0663 only'
        for i in idx:
            b = f'B{i:04d}'
            jobs_by_body[b] = [f'{s}_{t}' for s, t in gg.reference_assignment(b, pool_refs)]
    jobs = sorted({(b, k) for b, ks in jobs_by_body.items() for k in ks})
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    started = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    ia = (cpus, alloc_p, refs_dir, gate_p, setting, horizon, os.environ.get('G4D_REFCACHE'), os.environ.get('G4D_SAVE'))
    with mp.get_context('fork').Pool(len(cpus), initializer=_init, initargs=ia) as pool:
        res = pool.map(one_walk, jobs, chunksize=1)
    s = summarise(jobs_by_body, res)
    head = {'schema': 'physics-source-s0-g4d-development-run', 'label': label, 'kind': 'simulated, reference-tracking; development only',
            'note': note, 'jobs': jobs_spec, 'setting': setting, 'setting_sha256': sha(setting_p), 'horizon_s': horizon,
            'started_utc': started, 'finished_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'wall_s': time.time() - t0,
            'code_sha256': {f: sha(HERE / f) for f in CODE if (HERE / f).exists()}, 'gate_sha256': sha(gate_p),
            'allocation_sha256': sha(alloc_p), 'refs_dir': Path(refs_dir).name, 'judge': 'gate_apply_p12.per_walk', 'cpus': cpus}
    (out / f'{label}.json').write_text(json.dumps({**head, 'summary': s, 'walks': res}, default=float) + '\n')
    reg = os.environ.get('G4D_ATTEMPTS')
    if reg:
        rec = {'schema': 'physics-source-s0-g4c-attempt', 'label': label, 'design': setting['design'], 'tracker_kw': setting['tracker_kw'],
               'reference_kw': setting['reference_kw'], 'body': jobs_spec, 'horizon_s': horizon, 'started_utc': head['started_utc'],
               'finished_utc': head['finished_utc'], 'code_sha256': head['code_sha256'], 'gate_sha256': head['gate_sha256'],
               'refs_dir': head['refs_dir'], 'judge': head['judge'], 'cpu_affinity': cpus, 'note': note, 'runner': 'g4d_dev.py',
               'summary': {k: v for k, v in s.items() if k != 'per_body'},
               'walks': {f"{r['body']}|{r['key']}": {'fell_at_s': r.get('fell_at_s'), 'gate_pass': r['gate_pass'], 'gate_failed': r.get('gate_failed'),
                                                    'gate_numbers': {k: (r.get('gate_numbers') or {}).get(k) for k in
                                                                     ('speed_m_s', 'cadence_steps_min', 'stance_peak_bw', 'stance_time_s',
                                                                      'double_support_median', 'flight_fraction', 'residual_force_rms_bw')},
                                                    **({'error': r['error']} if 'error' in r else {})} for r in res}}
        with open(reg, 'a') as f:
            f.write(json.dumps(rec, default=float) + '\n')
    pr = {k: v for k, v in s.items() if k != 'per_body'}
    print(label, json.dumps(pr, default=float), 'wall', round(time.time() - t0), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])

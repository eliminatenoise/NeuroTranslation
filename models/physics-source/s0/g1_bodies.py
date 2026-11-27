"""G1 searches on body-table bodies warm-started from a solved body, then the three recorded walks of each body and
their per-walk realism-gate numbers (PROTOCOL.md 7.5 and 7.7). Environment B. Simulation only.

Per body, at most 1,200 rollouts (PROTOCOL.md 7.5), split over its three target speeds (ALLOCATION.json): 600 at the
middle speed starting from the warm-start parameters (step size 0.5), then 300 at each of the low and high speeds
starting from this body's middle-speed best if it survived the full 12 s, otherwise from the warm-start parameters.
Objective, controller, population and restart rule as g1_search.py. A body is 'solved' at a speed when its best
rollout survives 12 s. Each speed's best parameters are then walked once more with the 1 ms recorder (g1_walk.py).

Usage: python -I g1_bodies.py <out dir> <warm-start SUMMARY.json> <body ids, comma separated> <3d|planar> <cpu list>
       <private raw-walk dir>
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
import body_scaling as bs  # noqa: E402
import cmaes  # noqa: E402
import g1_reflex as g1  # noqa: E402
import g1_search as gs  # noqa: E402
import g1_walk as gw  # noqa: E402

ALLOCATION = HERE.parents[2] / 'worktrees' / 'physics-source-protocol' / 'models' / 'physics-source' / 'ALLOCATION.json'
SPLIT = {'mid': 600, 'low': 300, 'high': 300}
SPEED_INDEX = {'low': 0, 'mid': 1, 'high': 2}


def _record(task):
    body, mapping, params, v, raw_path = task
    k = (body, mapping)
    if k not in gs._W['walkers']:
        cls = g1.PlanarWalker if body.endswith('|planar') else g1.Walker
        gs._W['walkers'][k] = cls(gs._W['models'][body][0], gs._W['LocoCtrl'], mapping)
    w = gs._W['walkers'][k]
    t0 = time.perf_counter()
    raw = gw.record_walk(w, np.asarray(params), v)
    num = gw.walk_numbers(raw)
    Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(raw_path, **raw)
    num['record_wall_s'] = time.perf_counter() - t0
    num['raw_sha256'] = g1.sha256(raw_path)
    num['fingerprint'] = gs._W['models'][body][1]['fingerprint']
    return num


def _init_bodies(cpu_queue, rows):
    gs._init(cpu_queue, rows)
    import vlab_record
    for key, (model, info) in list(gs._W['models'].items()):
        info['fingerprint'] = vlab_record.model_fingerprint(model)


def main(out, warm_path, body_ids, variant, cpus, raw_root):
    out.mkdir(parents=True, exist_ok=False)
    LocoCtrl, base = g1.load_reflex(gs.REFLEX_SRC)
    warm = json.loads(warm_path.read_text())
    x0, mapping = np.array(warm['best_params']), warm['chosen_mapping']
    table = {r['body_id']: r for r in json.loads(ALLOCATION.read_text())['bodies']['table']}
    suffix = '|planar' if variant == 'planar' else ''
    keys = [b + suffix for b in body_ids]
    rows = {b + suffix: table[b] for b in body_ids}
    ctx = mp.get_context('fork')
    q = ctx.Queue()
    for c in cpus:
        q.put(c)
    log = open(out / 'gens.jsonl', 'w')
    t_start, core_s = time.time(), 0.0
    result = {b: {} for b in body_ids}
    with ctx.Pool(len(cpus), initializer=_init_bodies, initargs=(q, rows)) as pool:
        for phase in ('mid', 'low', 'high'):
            es, st = {}, {}
            for b, key in zip(body_ids, keys):
                v = table[b]['g1_target_speeds_m_s'][SPEED_INDEX[phase]]
                start = x0
                if phase != 'mid' and result[b]['mid']['solved']:
                    start = np.array(result[b]['mid']['best_params'])
                es[b] = cmaes.CMAES(start, gs.RESTART_SIGMA, gs.scales_for(base), gs.POP, gs.SEED + 11 * SPEED_INDEX[phase])
                st[b] = {'v': v, 'spent': 0, 'best_f': -np.inf, 'best_x': start.copy(), 'best_r': None, 'gen': 0,
                         'last_imp': 0, 'restarts': 0}
            while st[body_ids[0]]['spent'] + gs.POP <= SPLIT[phase]:
                asks = {b: es[b].ask() for b in body_ids}
                tasks = [(key, mapping, x, st[b]['v']) for b, key in zip(body_ids, keys) for x in asks[b]]
                res = pool.map(gs._eval, tasks, chunksize=1)
                core_s += sum(r['wall_s'] for r in res)
                for i, b in enumerate(body_ids):
                    rr = res[i * gs.POP:(i + 1) * gs.POP]
                    f = [r['J'] for r in rr]
                    s = st[b]
                    es[b].tell(asks[b], f)
                    s['spent'] += gs.POP
                    j = int(np.argmax(f))
                    if f[j] > s['best_f'] + gs.STALL_EPS:
                        s['last_imp'] = s['gen']
                    if f[j] > s['best_f']:
                        s['best_f'], s['best_x'], s['best_r'] = f[j], asks[b][j].copy(), rr[j]
                    s['gen'] += 1
                    if s['gen'] - s['last_imp'] >= gs.STALL_GENS:
                        s['restarts'] += 1
                        es[b] = cmaes.CMAES(s['best_x'], gs.RESTART_SIGMA, gs.scales_for(base), gs.POP,
                                            gs.SEED + 1000 + s['restarts'])
                        s['last_imp'] = s['gen']
                    log.write(json.dumps({'body': b, 'phase': phase, 'gen': s['gen'], 'spent': s['spent'],
                                          'best_J': s['best_f'], 'best_t_s': s['best_r']['t_s'],
                                          'gen_max_t_s': max(r['t_s'] for r in rr)}) + '\n')
                log.flush()
            for b in body_ids:
                s = st[b]
                result[b][phase] = {'target_speed_m_s': s['v'], 'rollouts': s['spent'], 'restarts': s['restarts'],
                                    'best_J': s['best_f'], 'best_rollout': s['best_r'],
                                    'solved': bool(s['best_r']['t_s'] >= g1.HORIZON_S), 'best_params': s['best_x'].tolist()}
        rec_tasks, order = [], []
        for b, key in zip(body_ids, keys):
            for phase in ('low', 'mid', 'high'):
                r = result[b][phase]
                rec_tasks.append((key, mapping, r['best_params'], r['target_speed_m_s'],
                                  str(raw_root / f'{b}-{phase}.npz')))
                order.append((b, phase))
        recs = pool.map(_record, rec_tasks, chunksize=1)
    for (b, phase), num in zip(order, recs):
        result[b][phase]['walk'] = num
    bodies_pass = {}
    for b in body_ids:
        walks = [result[b][p]['walk'] for p in ('low', 'mid', 'high')]
        n_pass = sum(1 for w in walks if w['pass'])
        n_fail = sum(1 for w in walks if w['pass'] is False)
        bodies_pass[b] = True if n_pass >= 2 else (False if n_fail >= 2 else None)
    summary = {'what': f'G1 {variant} searches and recorded walks on body-table bodies (simulation only, no measured-data term)',
               'variant': variant, 'protocol_generator': variant == '3d',
               'warm_start': {'file_sha256': g1.sha256(warm_path), 'mapping': mapping, 'best_J': warm['best_J']},
               'split': SPLIT, 'bodies': body_ids, 'result': result, 'body_passes': bodies_pass,
               'stance_time_bounds': 'not applied (GATE-THRESHOLDS.json not frozen); a body whose walks fail a fixed criterion fails regardless',
               'rollout_core_s': core_s, 'wall_s': time.time() - t_start, 'cpus': cpus,
               'code_sha256': {f: g1.sha256(HERE / f) for f in ('g1_reflex.py', 'g1_search.py', 'g1_bodies.py', 'g1_walk.py',
                                                                  'cmaes.py', 'body_scaling.py', 'vlab_record.py')}}
    (out / 'SUMMARY.json').write_text(json.dumps(summary, indent=1, default=gs.jsonable) + '\n')


if __name__ == '__main__':
    assert os.environ.get('OMP_NUM_THREADS') == '1'
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].split(','), sys.argv[4], gs.parse_cpus(sys.argv[5]),
         Path(sys.argv[6]))

"""G1 gain search on the nominal body (PROTOCOL.md 7.5): CMA-ES, population 24, at most 6,000 rollouts, objective of
g1_reflex.py (no measured-data term). Simulation only.

Rules fixed before the run:
- Nominal body: the unmodified model (every body-table factor at its unit value), target speed 1.25 m/s (the middle G1
  target speed of a speed factor 1 at stature 1.70 m).
- Start: the shipped baseline parameters; initial covariance diagonal with standard deviations
  0.2 * max(|p|, 0.5) per parameter, step size 1.
- Sensor mapping pilot: the three mappings of g1_reflex.MAPPINGS each run PILOT_GENS generations (24 rollouts each)
  with the same seed. The mapping with the highest best objective continues; a tie within 0.01 goes to 'consistent'.
  Its CMA-ES run continues until 6,000 nominal rollouts have been spent in total (pilot rollouts of every mapping
  included).
- Restart: if the best objective has not risen by more than 0.01 for 40 generations, CMA-ES restarts from the best
  parameters with step size 0.5 and the next seed.

Usage: python -I g1_search.py nominal|nominal-planar <out dir> <cpu list e.g. 17-31>

The planar fallback (nominal-planar) uses the same rules on the planarised nominal body (g1_reflex.planarise).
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

POP = 24
NOMINAL_CAP = 6000
PILOT_GENS = 20
V_NOMINAL = 1.25
SEED = 20261127
STALL_GENS, STALL_EPS, RESTART_SIGMA = 40, 0.01, 0.5
PRIVATE = HERE.parent / 'private'
REFLEX_SRC = PRIVATE / 'reflex-source-dl'

_W = {}


def jsonable(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def parse_cpus(s):
    out = []
    for part in s.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    assert all(16 <= c <= 31 for c in out) and len(out) <= 16
    return out


def _init(cpu_queue, rows):
    os.sched_setaffinity(0, {cpu_queue.get()})
    LocoCtrl, base = g1.load_reflex(REFLEX_SRC)
    nom = bs.Nominal()
    _W['LocoCtrl'] = LocoCtrl
    _W['models'] = {}
    for key, row in rows.items():
        model, spec, info = bs.build(nom.unit_row() if row is None else row, nom)
        if key.endswith('|planar'):
            model = g1.planarise(spec)
        _W['models'][key] = (model, info)
    _W['walkers'] = {}


def _eval(task):
    body, mapping, params, v = task
    k = (body, mapping)
    if k not in _W['walkers']:
        cls = g1.PlanarWalker if body.endswith('|planar') else g1.Walker
        _W['walkers'][k] = cls(_W['models'][body][0], _W['LocoCtrl'], mapping)
    t0 = time.perf_counter()
    r = _W['walkers'][k].rollout(params, v)
    r['wall_s'] = time.perf_counter() - t0
    return r


def scales_for(p):
    return 0.2 * np.maximum(np.abs(p), 0.5)


def run_nominal(out, cpus, planar=False):
    BODY = 'NOMINAL|planar' if planar else 'NOMINAL'
    out.mkdir(parents=True, exist_ok=False)
    LocoCtrl, base = g1.load_reflex(REFLEX_SRC)
    ctx = mp.get_context('fork')
    q = ctx.Queue()
    for c in cpus:
        q.put(c)
    log = open(out / 'gens.jsonl', 'w')
    t_start = time.time()
    spent = 0
    core_s = 0.0
    with ctx.Pool(len(cpus), initializer=_init, initargs=(q, {BODY: None})) as pool:
        es = {mpg: cmaes.CMAES(base, 1.0, scales_for(base), POP, SEED) for mpg in g1.MAPPINGS}
        for gen in range(PILOT_GENS):
            asks = {mpg: e.ask() for mpg, e in es.items()}
            tasks = [(BODY, mpg, x, V_NOMINAL) for mpg in g1.MAPPINGS for x in asks[mpg]]
            res = pool.map(_eval, tasks, chunksize=1)
            spent += len(tasks)
            core_s += sum(r['wall_s'] for r in res)
            for i, mpg in enumerate(g1.MAPPINGS):
                rr = res[i * POP:(i + 1) * POP]
                es[mpg].tell(asks[mpg], [r['J'] for r in rr])
                log.write(json.dumps({'phase': 'pilot', 'mapping': mpg, 'gen': gen, 'spent_total': spent,
                                      'best_J': es[mpg].best_f, 'gen_max_J': max(r['J'] for r in rr),
                                      'gen_median_J': float(np.median([r['J'] for r in rr])),
                                      'gen_max_t_s': max(r['t_s'] for r in rr), 'sigma': es[mpg].sigma}) + '\n')
            log.flush()
        pilot = {mpg: es[mpg].best_f for mpg in g1.MAPPINGS}
        top = max(pilot.values())
        chosen = 'consistent' if pilot['consistent'] >= top - 0.01 else max(pilot, key=pilot.get)
        e = es[chosen]
        best_x, best_f, best_r = e.best_x.copy(), e.best_f, None
        last_improve_gen, gen, restarts = 0, 0, 0
        while spent + POP <= NOMINAL_CAP:
            X = e.ask()
            res = pool.map(_eval, [(BODY, chosen, x, V_NOMINAL) for x in X], chunksize=1)
            spent += POP
            core_s += sum(r['wall_s'] for r in res)
            f = [r['J'] for r in res]
            e.tell(X, f)
            i = int(np.argmax(f))
            if f[i] > best_f + STALL_EPS:
                last_improve_gen = gen
            if f[i] > best_f:
                best_x, best_f, best_r = X[i].copy(), f[i], res[i]
                (out / 'BEST.json').write_text(json.dumps({'spent_total': spent, 'mapping': chosen, 'J': best_f,
                                                           'params': best_x.tolist(), 'rollout': best_r}, default=jsonable) + '\n')
            log.write(json.dumps({'phase': 'main', 'mapping': chosen, 'gen': gen, 'restart': restarts, 'spent_total': spent,
                                  'best_J': best_f, 'gen_max_J': f[i], 'gen_median_J': float(np.median(f)),
                                  'gen_max_t_s': max(r['t_s'] for r in res), 'sigma': e.sigma,
                                  'best_t_s': None if best_r is None else best_r['t_s'],
                                  'best_speed': None if best_r is None else best_r['mean_speed_m_s']}) + '\n')
            log.flush()
            gen += 1
            if gen - last_improve_gen >= STALL_GENS:
                restarts += 1
                e = cmaes.CMAES(best_x, RESTART_SIGMA, scales_for(base), POP, SEED + restarts)
                last_improve_gen = gen
        # re-evaluate the best parameters once (deterministic: must reproduce)
        check = pool.map(_eval, [(BODY, chosen, best_x, V_NOMINAL)])[0]
    summary = {'what': 'G1 nominal-body CMA-ES search (simulation only, no measured-data term)',
               'body': 'NOMINAL (unit factors)', 'planar': planar, 'target_speed_m_s': V_NOMINAL, 'pop': POP, 'cap': NOMINAL_CAP,
               'rollouts_spent': spent, 'pilot_gens': PILOT_GENS, 'pilot_best_J': pilot, 'chosen_mapping': chosen,
               'restarts': restarts, 'best_J': best_f, 'best_params': best_x.tolist(), 'best_rollout': best_r,
               'reevaluation': check, 'reevaluation_equal': bool(check['J'] == best_f),
               'rollout_core_s': core_s, 'wall_s': time.time() - t_start, 'cpus': cpus,
               'objective': {'horizon_s': g1.HORIZON_S, 'C_V': g1.C_V, 'C_A': g1.C_A, 'A_REF': g1.A_REF,
                             'fall_pelvis_fraction': g1.FALL_PELVIS_FRACTION, 'speed_window_s': g1.SPEED_WINDOW_S},
               'code_sha256': {f: g1.sha256(HERE / f) for f in ('g1_reflex.py', 'g1_search.py', 'cmaes.py', 'body_scaling.py')},
               'reflex_files_sha256': g1.REFLEX_FILES, 'reflex_url': g1.REFLEX_URL}
    (out / 'SUMMARY.json').write_text(json.dumps(summary, indent=1, default=jsonable) + '\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'best_params'}, indent=1, default=jsonable))


if __name__ == '__main__':
    assert os.environ.get('OMP_NUM_THREADS') == '1'
    if sys.argv[1] in ('nominal', 'nominal-planar'):
        run_nominal(Path(sys.argv[2]), parse_cpus(sys.argv[3]), planar=sys.argv[1] == 'nominal-planar')

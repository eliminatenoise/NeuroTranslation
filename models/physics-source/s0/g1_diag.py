"""Diagnostic G1 searches on the nominal body beyond the protocol's 6,000-rollout cap. They cannot count as G1 under
the admitted protocol; they test whether the nominal 3D failure is a budget artefact. Same objective, controller,
population and restart rule as g1_search.py. Simulation only.

Runs (all 3D, nominal body, target 1.25 m/s), fixed before running:
  D1-s<k>: mapping 'consistent', start from the shipped baseline, seeds SEED+101..104, 12,000 rollouts each.
  D2-s<k>: mapping of the planar fallback's winner, start from the planar fallback's best parameters, step size 0.5,
           seeds SEED+201..202, 12,000 rollouts each.
  D3-s<k>: mapping 'published', start from the 3D nominal search's best parameters, step size 0.5,
           seeds SEED+301..302, 12,000 rollouts each.
A run stops early when one of its rollouts survives the full 12 s.

Usage: python -I g1_diag.py <out dir> <3D SUMMARY.json> <planar SUMMARY.json> <cpu list>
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
import cmaes  # noqa: E402
import g1_reflex as g1  # noqa: E402
import g1_search as gs  # noqa: E402

CAP = 12000


def main(out, s3d, splanar, cpus):
    out.mkdir(parents=True, exist_ok=False)
    LocoCtrl, base = g1.load_reflex(gs.REFLEX_SRC)
    S3, SP = json.loads(s3d.read_text()), json.loads(splanar.read_text())
    runs = {}
    for k in range(4):
        runs[f'D1-s{k}'] = ('consistent', cmaes.CMAES(base, 1.0, gs.scales_for(base), gs.POP, gs.SEED + 101 + k))
    for k in range(2):
        runs[f'D2-s{k}'] = (SP['chosen_mapping'], cmaes.CMAES(np.array(SP['best_params']), gs.RESTART_SIGMA,
                                                              gs.scales_for(base), gs.POP, gs.SEED + 201 + k))
        runs[f'D3-s{k}'] = ('published', cmaes.CMAES(np.array(S3['best_params']), gs.RESTART_SIGMA,
                                                      gs.scales_for(base), gs.POP, gs.SEED + 301 + k))
    st = {r: {'spent': 0, 'best_f': -np.inf, 'best_x': None, 'best_r': None, 'last_imp': 0, 'gen': 0, 'restarts': 0,
              'done': False, 'seed_next': 1000 * (i + 1)} for i, r in enumerate(runs)}
    ctx = mp.get_context('fork')
    q = ctx.Queue()
    for c in cpus:
        q.put(c)
    log = open(out / 'gens.jsonl', 'w')
    t_start, core_s = time.time(), 0.0
    with ctx.Pool(len(cpus), initializer=gs._init, initargs=(q, {'NOMINAL': None})) as pool:
        while not all(s['done'] for s in st.values()):
            active = [r for r in runs if not st[r]['done']]
            asks = {r: runs[r][1].ask() for r in active}
            tasks = [('NOMINAL', runs[r][0], x, gs.V_NOMINAL) for r in active for x in asks[r]]
            res = pool.map(gs._eval, tasks, chunksize=1)
            core_s += sum(x['wall_s'] for x in res)
            for i, r in enumerate(active):
                rr = res[i * gs.POP:(i + 1) * gs.POP]
                f = [x['J'] for x in rr]
                s = st[r]
                runs[r][1].tell(asks[r], f)
                s['spent'] += gs.POP
                j = int(np.argmax(f))
                if f[j] > s['best_f'] + gs.STALL_EPS:
                    s['last_imp'] = s['gen']
                if f[j] > s['best_f']:
                    s['best_f'], s['best_x'], s['best_r'] = f[j], asks[r][j].copy(), rr[j]
                s['gen'] += 1
                log.write(json.dumps({'run': r, 'gen': s['gen'], 'spent': s['spent'], 'best_J': s['best_f'],
                                      'best_t_s': s['best_r']['t_s'], 'gen_max_t_s': max(x['t_s'] for x in rr),
                                      'sigma': runs[r][1].sigma, 'restarts': s['restarts']}) + '\n')
                if max(x['t_s'] for x in rr) >= g1.HORIZON_S or s['spent'] + gs.POP > CAP:
                    s['done'] = True
                elif s['gen'] - s['last_imp'] >= gs.STALL_GENS:
                    s['restarts'] += 1
                    runs[r] = (runs[r][0], cmaes.CMAES(s['best_x'], gs.RESTART_SIGMA, gs.scales_for(base), gs.POP,
                                                       gs.SEED + s['seed_next'] + s['restarts']))
                    s['last_imp'] = s['gen']
            log.flush()
    summary = {'what': 'diagnostic G1 nominal-body searches beyond the protocol cap (cannot count as G1)',
               'cap_per_run': CAP, 'rollout_core_s': core_s, 'wall_s': time.time() - t_start, 'cpus': cpus,
               'runs': {r: {'mapping': runs[r][0], 'spent': s['spent'], 'restarts': s['restarts'], 'best_J': s['best_f'],
                            'best_rollout': s['best_r'], 'best_params': None if s['best_x'] is None else s['best_x'].tolist()}
                        for r, s in st.items()},
               'code_sha256': {f: g1.sha256(HERE / f) for f in ('g1_reflex.py', 'g1_search.py', 'g1_diag.py', 'cmaes.py')}}
    (out / 'SUMMARY.json').write_text(json.dumps(summary, indent=1, default=gs.jsonable) + '\n')


if __name__ == '__main__':
    assert os.environ.get('OMP_NUM_THREADS') == '1'
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), gs.parse_cpus(sys.argv[4]))

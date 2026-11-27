"""Judge every simulated walk that exists in S0 against the frozen gate (GATE-THRESHOLDS.json). Environment B.
Simulation only (the gate thresholds were derived from the 18 training people beforehand; no measured file is read).

Walk sets:
- G1 (3D, protocol generator): the best rollout of the nominal-body search (part 0c), re-recorded from its saved
  parameters with the part 0c recorder (g1_walk.record_walk), and the best rollout of each diagnostic search beyond
  the cap (part 0c, D1-D3).
- G1-cal (protocol generator, run once in part 0e): the best rollout of its nominal-body search.
- G1 planar fallback (not a protocol generator): the 18 recorded walks of the six extreme bodies (part 0c).
- Published policy walk (unscreened control; licence-clean, Apache-2.0): the 20 s nominal walk of part 0a.
A walk without a logged residual must have no external support: the floor-unexplained force (whole-model momentum
change minus floor force and gravity, g1_walk.walk_numbers) is checked against the tracking-residual allowance
(RMS at most 5% of body weight) as criterion external_force; the planar joints fail it.
Corpus criteria (joint box, onset rate) are computed over the passing walks; over all walks they are reported only.

Usage: python -I gate_judge.py <GATE-THRESHOLDS.json> <LAB-FACTS.json> <out json> [g1cal SUMMARY.json]
"""
import glob
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import body_scaling as bs  # noqa: E402
import gate_apply as ga  # noqa: E402
import g1_reflex as g1  # noqa: E402
import g1_search as gs  # noqa: E402
import g1_walk as gw  # noqa: E402

PRIVATE = HERE.parent / 'private'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def judge(raw, G, label, facts, external_check=True):
    pw = ga.per_walk(raw, G)
    out = {'label': label, 'per_walk': pw}
    if external_check and 'extra_P' in raw:
        num = gw.walk_numbers(raw)
        u = num.get('unexplained_force_rms_bw')
        if u is not None:
            tot = float(np.sqrt(u['forward'] ** 2 + u['lateral'] ** 2 + u['vertical'] ** 2))
            ok = tot <= G['per_walk']['tracking_residual_rms_max_bw']
            pw['unexplained_force_rms_bw'] = u
            pw['criteria']['external_force'] = bool(ok)
            if not ok:
                pw['failed'] = sorted(set(pw.get('failed', []) + ['external_force']))
            pw['pass'] = bool(pw['pass'] and ok)
    X, O, travs = ga.traversal_rows(raw, facts, label) if len(raw['foot_fz_pre']) > 4500 else (np.zeros((0, 3)), np.zeros((0, 4)), [])
    out['traversals'] = len(travs)
    out['_X'], out['_O'] = X, O
    return out


def record_g1(walker_cls, model, LocoCtrl, mapping, params, v):
    w = walker_cls(model, LocoCtrl, mapping)
    return w, gw.record_walk(w, np.asarray(params), v)


def main(gate_p, facts_p, out_p, g1cal_summary=None):
    G = json.loads(Path(gate_p).read_text())
    facts = json.loads(Path(facts_p).read_text())
    nom = bs.Nominal()
    LocoCtrl, base = g1.load_reflex(gs.REFLEX_SRC)
    m, spec, _ = bs.build(nom.unit_row(), nom)
    res = {'schema': 'physics-source-s0-gate-applied', 'gate_thresholds_sha256': sha(gate_p), 'sets': {}}

    def summarise(name, items, generator_kind, counts_for_go_no_go):
        passing = [it for it in items if it['per_walk']['pass']]
        corp_pass = ga.corpus([it['_X'] for it in passing], [it['_O'] for it in passing], G)
        corp_all = ga.corpus([it['_X'] for it in items], [it['_O'] for it in items], G)
        for it in items:
            it.pop('_X')
            it.pop('_O')
        res['sets'][name] = {'kind': generator_kind, 'counts_for_go_no_go': counts_for_go_no_go, 'walks': len(items),
                             'walks_passing': len(passing), 'corpus_over_passing_walks': corp_pass,
                             'corpus_over_all_walks_reported_only': corp_all,
                             'failed_criteria_counts': {k: sum(k in it['per_walk'].get('failed', []) for it in items)
                                                        for k in ('no_fall', 'speed', 'cadence', 'peak_force', 'stance_time', 'double_support',
                                                                  'flight', 'closure', 'tracking_residual', 'external_force')},
                             'items': items}
        print(name, len(items), 'passing', len(passing), flush=True)

    # G1 3D nominal best and beyond-cap diagnostics
    items = []
    best = json.loads((HERE / 'logs/g1/nominal/BEST.json').read_text())
    _, raw = record_g1(g1.Walker, m, LocoCtrl, best['mapping'], best['params'], 1.25)
    items.append(judge(raw, G, 'G1|nominal|protocol-run-best', facts))
    diag = HERE / 'logs/g1/diag-beyond-cap/SUMMARY.json'
    if diag.exists():
        dg = json.loads(diag.read_text())
        for run, r in dg.get('runs', {}).items():
            if 'best_params' in r:
                _, raw = record_g1(g1.Walker, m, LocoCtrl, r['mapping'], r['best_params'], 1.25)
                items.append(judge(raw, G, f'G1|nominal|beyond-cap-{run}', facts))
    summarise('G1', items, 'simulated, generated', True)

    if g1cal_summary:
        sm = json.loads(Path(g1cal_summary).read_text())
        _, raw = record_g1(g1.Walker, m, LocoCtrl, sm['chosen_mapping'], sm['best_params'], 1.25)
        summarise('G1-cal', [judge(raw, G, 'G1-cal|nominal|best', facts)], 'simulated, generated, calibrated', True)

    items = []
    for f in sorted(glob.glob(str(PRIVATE / 'sim/g1-planar-extremes/*.npz'))):
        raw = dict(np.load(f))
        items.append(judge(raw, G, 'G1-planar|' + Path(f).stem, facts))
    summarise('G1-planar-fallback', items, 'not a protocol generator', False)

    raw = dict(np.load(PRIVATE / 'sim/policy-walk-20s-final/RAW.npz'))
    pel = raw['pelvis_xyz'][:, :2]
    dvec = pel[-1] - pel[2000]
    raw['forward_dir'] = dvec / np.linalg.norm(dvec)
    raw['fell_at_s'] = np.float64(np.nan)
    import g4_track as gt
    import g4_reference as gr
    raw['standing_pelvis_z'] = np.float64(gt.standing_pelvis_height(m, gr.Kin(m)))
    summarise('published-policy-unscreened', [judge(raw, G, 'policy|nominal|20s', facts, external_check=False)],
              'simulated, generated (unscreened control)', False)
    Path(out_p).write_text(json.dumps(res, indent=1, default=gw.jsonable) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:5])

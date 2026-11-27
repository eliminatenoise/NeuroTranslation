"""Builds G4C-ENGINEERING.json, the compact record of the G4 engineering part (nominal body, environment B, simulated
values only), from the attempt register and the search records of the track folder. The full files stay in the track
folder because of their size; this record gives their sha256, every attempt with its settings and per-walk numbers,
and a summary of each search. Nothing is judged here: the per-walk results are the ones the plates 1-2 judge
(gate_apply_p12.per_walk, GATE-THRESHOLDS-P12.json) gave when each walk was run.

Usage: python -I g4c_record.py <logs/g4c folder> <out json>
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

WALK_COLUMNS = ['fell_at_s', 'gate_pass', 'gate_failed', 'speed_m_s', 'cadence_steps_min', 'stance_peak_bw_median',
                'stance_peak_bw_p99', 'stance_time_s_median', 'double_support_median', 'flight_fraction',
                'residual_force_rms_bw', 'activation_mean', 'track_err_q_rms_deg_median']
STOP_RULE = ('Stop when the nominal body walks under the frozen plates 1-2 gate, or when the engineering time box '
             '(about a day of work in this part) is used.')
STOP_STATEMENT = ('Stopped on the first condition: walks of the nominal body pass the frozen plates 1-2 gate on some '
                  'training-people references (attempt_walks_passing_the_gate, all_reference_attempts). The time box '
                  'was not used up. The pass holds on a small share of the 54 references; stance peak force is the '
                  'criterion that fails most often, so the tracking controller is not ready for the body sweep.')
CHOICE_NOTE = ('Controller and reference settings were chosen on training-people reference walks only. No search '
               'objective holds a gate threshold or any measured force; the gate result of every walk was logged '
               'beside the objective, and settings picked by looking at a logged gate result say so in their note. '
               'A count of passing references on the nominal body is therefore a development number, not an '
               'independent estimate.')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rnd(x, n=4):
    return round(float(x), n) if isinstance(x, (int, float)) and not isinstance(x, bool) else x


def walk_row(w):
    g = w.get('gate_numbers') or {}
    pk = g.get('stance_peak_bw') or {}
    st = g.get('stance_time_s') or {}
    tr = w.get('track') or {}
    row = [w.get('fell_at_s', g.get('fell_at_s')), w.get('gate_pass'), w.get('gate_failed'), g.get('speed_m_s'),
           g.get('cadence_steps_min'), pk.get('median'), pk.get('p99'), st.get('median'), g.get('double_support_median'),
           g.get('flight_fraction'), g.get('residual_force_rms_bw'), tr.get('activation_mean', w.get('act_mean')),
           tr.get('track_err_q_rms_deg_median', w.get('err_med_deg'))]
    return [rnd(v) for v in row]


def attempt(r):
    walks = r.get('walks') or {}
    n_pass = sum(1 for w in walks.values() if w.get('gate_pass'))
    failed = Counter(c for w in walks.values() for c in (w.get('gate_failed') or []))
    return {'label': r.get('label'), 'design': r.get('design'), 'started_utc': r.get('started_utc'),
            'failed_counts': dict(failed),
            'note': r.get('note'), 'horizon_s': r.get('horizon_s'), 'refs_dir': r.get('refs_dir'),
            'judge': r.get('judge'), 'tracker_kw': r.get('tracker_kw'), 'reference_kw': r.get('reference_kw'),
            'code_sha256': {k: v for k, v in (r.get('code_sha256') or {}).items()
                            if k in ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py', 'g4c_trials.py')},
            'walks_n': len(walks), 'walks_whole_horizon': sum(1 for w in walks.values() if w.get('fell_at_s') is None),
            'walks_gate_pass': n_pass, 'walks': {k: walk_row(w) for k, w in walks.items()}}


def search(folder):
    f = folder / 'search.jsonl'
    rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    setup = json.loads((folder / 'setup.json').read_text()) if (folder / 'setup.json').exists() else None
    keys = sorted({k for r in rows for k in r['walks']})
    judged = any('gate_pass' in w for r in rows for w in r['walks'].values())
    out = {'file_sha256': sha(f), 'candidates': len(rows), 'generations': 1 + max(r['gen'] for r in rows),
           'setup': None if setup is None else {k: setup.get(k) for k in ('refs_dir', 'keys', 'base_design', 'fixed',
                                                                         'reference_kw', 'x0', 'params', 'popsize',
                                                                         'horizon_s', 'judge_logged')},
           'reference_keys': keys, 'gate_logged': judged}
    best = max(rows, key=lambda r: r['J'])
    out['highest_objective'] = {'tag': best['tag'], 'J': rnd(best['J']), 'params': best['params'],
                                'walks': {k: walk_row(w) for k, w in best['walks'].items()} if judged else
                                {k: {'survival_s': w.get('survival_s'), 'res_rms_bw': rnd(w.get('res_rms_bw')),
                                     'err_med_deg': rnd(w.get('err_med_deg'))} for k, w in best['walks'].items()}}
    if judged:
        per_key = {}
        for k in keys:
            ws = [r['walks'][k] for r in rows if k in r['walks']]
            failed = Counter(c for w in ws for c in (w.get('gate_failed') or []))
            per_key[k] = {'candidates': len(ws), 'whole_horizon': sum(1 for w in ws if w.get('survival_s', 0) >= 11.99),
                          'gate_pass': sum(1 for w in ws if w.get('gate_pass')), 'failed_counts': dict(failed)}
        out['per_reference'] = per_key
        npass = Counter(sum(1 for w in r['walks'].values() if w.get('gate_pass')) for r in rows)
        out['candidates_by_number_of_passing_walks'] = {str(k): v for k, v in sorted(npass.items())}
        out['candidates_with_a_passing_walk'] = [
            {'tag': r['tag'], 'J': rnd(r['J']), 'passing': [k for k, w in r['walks'].items() if w.get('gate_pass')]}
            for r in sorted(rows, key=lambda r: -r['J']) if any(w.get('gate_pass') for w in r['walks'].values())]
    return out


def main(logs, out_p):
    logs = Path(logs)
    reg = logs / 'ATTEMPTS.jsonl'
    recs = [json.loads(l) for l in reg.read_text().splitlines() if l.strip()]
    attempts = [attempt(r) for r in recs]
    searches = {d.name: search(d) for d in sorted(logs.glob('search-S*')) if (d / 'search.jsonl').exists()
                and (d / 'search.jsonl').stat().st_size > 0}
    passing = [{'label': a['label'], 'reference': k} for a in attempts for k, w in a['walks'].items() if w[1]]
    rec = {'schema': 'physics-source-s0-g4c-engineering', 'body': 'NOMINAL', 'simulated_values_only': True,
           'judge': 'gate_apply_p12.per_walk', 'gate_thresholds': 'GATE-THRESHOLDS-P12.json',
           'gate_sha256': next((r['gate_sha256'] for r in reversed(recs) if r.get('gate_sha256')), None),
           'stop_rule': STOP_RULE, 'stop_statement': STOP_STATEMENT, 'choice_note': CHOICE_NOTE,
           'all_reference_attempts': [{k: a[k] for k in ('label', 'walks_n', 'walks_whole_horizon', 'walks_gate_pass',
                                                         'failed_counts')} for a in attempts if a['walks_n'] > 9],
           'attempt_register': {'file': 'logs/g4c/ATTEMPTS.jsonl', 'sha256': sha(reg), 'records': len(recs)},
           'walk_columns': WALK_COLUMNS, 'attempts': attempts, 'attempt_walks_passing_the_gate': passing,
           'searches': searches}
    Path(out_p).write_text(json.dumps(rec, indent=1, default=float) + '\n')
    print('attempts', len(attempts), 'passing walks in attempts', len(passing), 'searches', list(searches))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

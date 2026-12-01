"""Builds G4D-DEVELOPMENT.json, the record of the further G4 engineering attempt that lead decision 11 allowed
(development bodies B0600 to B0663, environment B, simulated values only), from the attempt's private run records.
The run records stay in the track's private folder; this record gives the sha256 of each, one entry per run and the
checks the recorder made on them. Nothing is simulated and nothing is judged here: every per-walk verdict is the one
the plates 1-2 judge (gate_apply_p12.per_walk, GATE-THRESHOLDS-P12.json) gave when the walk was run. The body counts
are recounted here from the walk rows and compared with the summary each run wrote.

The records support no claim: they are development numbers of an attempt that was interrupted before any setting was
frozen.

Usage: python -I g4d_record.py <attempt folder> <references folder> <attempt register jsonl> <out json>
  attempt folder     dev/*.json (one record per run), settings/*.json, regression-check-20261201/, SHA256SUMS-*.txt
  references folder  REFERENCES.json and the REF-*.npz files of the 54 training references (names only are read)
"""
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF_RULE = 'physics-source-g4-ref-v1'  # the rule of g4_generate.reference_assignment, repeated here without its imports
DEV_FIRST, DEV_LAST = 600, 663
CODE_FILES = ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py', 'g4d_dev.py', 'g4d_search.py')
CODE_COMMIT = '644d329'
DECISIONS_FILE_SHA256_WITH_DECISION_11 = '212a9e4d31c77d7865184501d079f7d165acd01e6d9d2309807972cb2c3142fb'
KIND = 'simulated, reference-tracking; development only'
NO_CLAIM = ('These records support no claim. They are development numbers of an attempt that was interrupted before '
            'any setting was frozen; every value is simulated; every run was judged with the frozen gate in view and '
            'later settings were chosen with those verdicts in view; the best run is the best of 26 tries on 16 '
            'bodies, so it says nothing reliable about a table run.')
PROHIBITION = ('No constant of the controller, the reference builder or any search objective may be set from a gate '
               'threshold or from a measured force; a force target may come only from a reference\'s own kinematics '
               'and the body\'s mass.')
COMPARE_KEYS = ('fell_at_s', 'gate_pass', 'gate_failed', 'gate_numbers', 'stances', 'track', 'target_speed_m_s',
                'stride_time_s')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def rnd(x, n=4):
    return round(float(x), n) if isinstance(x, (int, float)) and not isinstance(x, bool) else x


def reference_pool(refs_dir):
    idx = load(Path(refs_dir) / 'REFERENCES.json')
    pool = []
    for w in idx['walks']:
        if w.get('ok') and (Path(refs_dir) / f"REF-{w['key']}.npz").exists():
            subj, trial = w['key'].split('_')
            pool.append((subj, int(trial)))
    return sorted(pool)


def reference_assignment(body_id, pool):
    out = []
    for w in range(3):
        p = min(pool, key=lambda p: hashlib.sha256(f'{REF_RULE}|{body_id}|{w}|{p[0]}|{p[1]}'.encode()).hexdigest())
        out.append(f'{p[0]}_{p[1]}')
    return out


def body_list(ids):
    idx = sorted(int(b[1:]) for b in ids)
    if idx == list(range(idx[0], idx[-1] + 1)):
        return f'B{idx[0]:04d}-B{idx[-1]:04d}'
    return [f'B{i:04d}' for i in idx]


def setting_difference(setting, base):
    d = {}
    for part in ('tracker_kw', 'reference_kw'):
        a, b = setting.get(part) or {}, base.get(part) or {}
        for k in sorted(set(a) | set(b)):
            if a.get(k, '<absent>') != b.get(k, '<absent>'):
                d[f'{part}.{k}'] = a.get(k, '<absent>')
    if setting.get('design') != base.get('design'):
        d['design'] = setting.get('design')
    return d


def gate_numbers(gate):
    """Every threshold number of the gate file's per-walk and per-generator rules, with the place it stands in."""
    out = {}

    def walk(o, pre):
        if isinstance(o, bool) or o is None or isinstance(o, str):
            return
        if isinstance(o, (int, float)):
            out.setdefault(float(o), []).append(pre)
        elif isinstance(o, dict):
            for k, v in o.items():
                walk(v, f'{pre}/{k}')
        else:
            for i, v in enumerate(o):
                walk(v, f'{pre}[{i}]')

    pw = {k: v for k, v in gate['per_walk'].items() if k != 'fixed'}
    walk(pw, 'per_walk')
    out.setdefault(20.0, []).append('per_walk/both_feet_below_20N_fraction_max (the 20 N loaded level)')
    pg = gate['per_generator']
    box = pg['joint_box']
    walk({f: {'low': v['low'], 'high': v['high']} for f, v in box['features'].items()}, 'per_generator/joint_box')
    walk(box['min_share_inside_jointly'], 'per_generator/joint_box/min_share_inside_jointly')
    walk({p: {'low': v['low'], 'high': v['high']} for p, v in pg['onset_rate_per_traversal']['plates'].items()},
         'per_generator/onset_rate_per_traversal')
    out.setdefault(128.0, []).append('go_no_go (128 passing bodies)')
    return out


def run_entry(path, pool, table, register, settings_by_sha, base, first_code, final_code):
    d = load(path)
    s = d['summary']
    walks = d['walks']
    by = {(w['body'], w['key']): w for w in walks}
    assert len(by) == len(walks), f'{path.name}: a walk appears twice'
    errors = [w for w in walks if 'error' in w]
    per_body = s['per_body']
    n_last = n_pass = n_rule = n_once = n_rep = 0
    passing_walks, passing_bodies = [], {}
    by_count = Counter()
    rule_ok = True
    for body in sorted(per_body):
        keys = per_body[body]['references']
        i = int(body[1:])
        assert DEV_FIRST <= i <= DEV_LAST, f'{path.name}: {body} is not a development body'
        assert table[i]['body_id'] == body
        rule_ok &= keys == reference_assignment(body, pool)
        ok = [bool(by[(body, k)]['gate_pass']) for k in keys]
        n_last += sum(1 for k in keys if by[(body, k)].get('fell_at_s') is None and 'error' not in by[(body, k)])
        n_pass += sum(ok)
        by_count[sum(ok)] += 1
        n_rep += len(set(keys)) < 3
        passed = sorted({k for k, o in zip(keys, ok) if o})
        passing_walks += [f'{body}|{k}' for k, o in zip(keys, ok) if o]
        if sum(ok) >= 2:
            n_rule += 1
            passing_bodies[body] = {'passing_walks': int(sum(ok)), 'distinct_passing_references': passed}
        n_once += len(passed) >= 2
    used = {(b, k) for b in per_body for k in per_body[b]['references']}
    assert used == set(by), f'{path.name}: walk rows and per-body references differ'
    recount = {'walks': 3 * len(per_body), 'walks_lasting': n_last, 'walks_passing': n_pass,
               'bodies_passing_protocol_rule': n_rule, 'bodies_passing_repeated_reference_counted_once': n_once,
               'bodies_with_a_repeated_reference': n_rep}
    recount_ok = all(s[k] == v for k, v in recount.items()) and s['bodies'] == len(per_body)
    lasting = [w for w in walks if w.get('fell_at_s') is None and 'error' not in w]
    failed = Counter(c for w in lasting for c in (w.get('gate_failed') or []))
    # a walk on a repeated reference is one row but counts twice among the body's three walks
    weight = Counter((b, k) for b in per_body for k in per_body[b]['references'])
    failed_w = Counter()
    for w in lasting:
        for c in w.get('gate_failed') or []:
            failed_w[c] += weight[(w['body'], w['key'])]
    assert dict(failed_w) == {k: v for k, v in s['failed_criteria_among_lasting'].items() if v}, path.name
    setting_file = settings_by_sha.get(d['setting_sha256'])
    code = {k: d['code_sha256'][k] for k in ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py', 'g4d_dev.py')
            if k in d['code_sha256']}
    three = {k: code[k] for k in ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py')}
    state = ('the first run\'s code' if three == first_code else
             'as committed' if three == final_code else 'an intermediate state of the attempt, not committed')
    reg = register.get(d['label'])
    if reg is not None:
        assert reg['started_utc'] == d['started_utc'] and reg['finished_utc'] == d['finished_utc'], d['label']
    return {
        'label': d['label'],
        'role': 'development run' if reg is not None else
                'regression run of the new code with a setting already run; not counted among the development runs',
        'in_the_attempt_register': reg is not None,
        'note': d.get('note'),
        'setting': {'name': d['setting'].get('name'), 'file': f'settings/{setting_file}' if setting_file else None,
                    'sha256': d['setting_sha256'], 'differs_from_B52': setting_difference(d['setting'], base)},
        'record': {'file': f'dev/{path.name}', 'sha256': sha(path)},
        'started_utc': d['started_utc'], 'finished_utc': d['finished_utc'], 'wall_s': round(d['wall_s'], 1),
        'horizon_s': d['horizon_s'], 'cpus': d['cpus'],
        'bodies': len(per_body), 'body_ids': body_list(per_body),
        'walks': recount['walks'], 'distinct_walks': len(walks), 'walks_with_an_error': len(errors),
        'walks_lasting': n_last, 'walks_passing': n_pass,
        'bodies_passing_protocol_rule': n_rule,
        'bodies_passing_repeated_reference_counted_once': n_once,
        'bodies_by_passing_walks': {str(k): by_count.get(k, 0) for k in range(4)},
        'bodies_with_a_repeated_reference': n_rep,
        'passing_bodies': passing_bodies, 'passing_walks': passing_walks,
        'failed_criteria_among_lasting': dict(sorted(failed_w.items(), key=lambda kv: (-kv[1], kv[0]))),
        'medians_over_lasting': {k: rnd(v) for k, v in s['medians_over_lasting'].items()},
        'code_sha256': code, 'code_state': state,
        'gate_sha256': d['gate_sha256'], 'allocation_sha256': d['allocation_sha256'], 'judge': d['judge'],
        'references_folder': d['refs_dir'], 'kind': d['kind'],
        'checks': {'recount_from_walk_rows_equals_the_run_summary': bool(recount_ok),
                   'every_body_in_B0600_to_B0663': True,
                   'references_equal_the_hash_rule_draw_from_the_54': bool(rule_ok)},
    }, d


def compare_walks(a, b):
    """Rows of record a against the rows of record b for the same body and reference."""
    rb = {(w['body'], w['key']): w for w in b['walks']}
    same, differ = 0, []
    for w in a['walks']:
        o = rb.get((w['body'], w['key']))
        if o is not None and all(w.get(k) == o.get(k) for k in COMPARE_KEYS):
            same += 1
        else:
            differ.append(f"{w['body']}|{w['key']}")
    return same, differ


def checksum_list(path):
    rows = [l.split(None, 1) for l in Path(path).read_text().splitlines() if l.strip()]
    return [(h, n.strip()) for h, n in rows]


def main(attempt, refs_dir, register_p, out_p):
    attempt = Path(attempt)
    alloc_p, gate_p, base_p = HERE.parent / 'ALLOCATION.json', HERE / 'GATE-THRESHOLDS-P12.json', HERE / 'G4-SETTING-B52.json'
    alloc, gate, base = load(alloc_p), load(gate_p), load(base_p)
    table = alloc['bodies']['table']
    pool = reference_pool(refs_dir)
    people = sorted({p[0] for p in pool})
    known = sorted(alloc['training_people_known']['earlier_fit_role'] + alloc['training_people_known']['earlier_validation_role'])
    assert len(pool) == 54 and people == known, 'the pool is not the 54 walks of the 18 known training people'
    rows = [json.loads(l) for l in Path(register_p).read_text().splitlines() if l.strip()]
    register = {r['label']: r for r in rows if r.get('runner') == 'g4d_dev.py'}
    register_rows = [i + 1 for i, r in enumerate(rows) if r.get('runner') == 'g4d_dev.py']
    settings_by_sha = {sha(p): p.name for p in sorted((attempt / 'settings').glob('*.json'))}
    result = load(HERE / 'G4-GENERATION-RESULT.json')
    first_code = {k: result['code_sha256'][k] for k in ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py')}
    final_code = {k: sha(HERE / k) for k in ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py')}

    # every file of the checksum list of run records and settings is present and unchanged
    sums = checksum_list(attempt / 'SHA256SUMS-dev-settings.txt')
    assert all(sha(attempt / n) == h for h, n in sums), 'a run record or settings file differs from its checksum'
    dev_files = sorted((attempt / 'dev').glob('*.json'))
    assert sorted(n for _, n in sums if n.startswith('dev/')) == [f'dev/{p.name}' for p in dev_files]

    runs, raw = [], {}
    for p in dev_files:
        e, d = run_entry(p, pool, table, register, settings_by_sha, base, first_code, final_code)
        runs.append(e)
        raw[e['label']] = d
    runs.sort(key=lambda e: e['started_utc'])
    dev = [e for e in runs if e['in_the_attempt_register']]
    other = [e for e in runs if not e['in_the_attempt_register']]
    assert sorted(register) == sorted(e['label'] for e in dev), 'register rows and run records differ'
    assert all(e['walks_with_an_error'] == 0 for e in runs)
    assert all(e['gate_sha256'] == sha(gate_p) and e['allocation_sha256'] == sha(alloc_p) for e in runs)

    all_bodies = sorted({b for d in raw.values() for b in d['summary']['per_body']})
    all_refs = sorted({w['key'] for d in raw.values() for w in d['walks']})
    pool_keys = {f'{p[0]}_{p[1]}' for p in pool}
    assert set(all_refs) <= pool_keys
    screening = next(e['body_ids'] for e in dev if e['bodies'] == 16)
    assert all(e['body_ids'] == screening for e in runs if e['bodies'] == 16)

    best = max(dev, key=lambda e: (e['bodies_passing_protocol_rule'], e['bodies_passing_repeated_reference_counted_once']))
    top = [e['label'] for e in dev if e['bodies_passing_protocol_rule'] == best['bodies_passing_protocol_rule']]
    baseline = next(e for e in dev if e['setting']['sha256'] == sha(base_p) and e['bodies'] == 64)
    b_raw = raw[baseline['label']]
    b16 = {}
    for body in screening:
        keys = b_raw['summary']['per_body'][body]['references']
        ok = [k for k in keys if any(w['body'] == body and w['key'] == k and w['gate_pass'] for w in b_raw['walks'])]
        b16[body] = ok
    base16 = {'bodies': 16,
              'walks_passing': sum(len(v) for v in b16.values()),
              'bodies_passing_protocol_rule': sum(len(v) >= 2 for v in b16.values()),
              'bodies_passing_repeated_reference_counted_once': sum(len(set(v)) >= 2 for v in b16.values()),
              'passing_walks': [f'{b}|{k}' for b, v in b16.items() for k in v]}

    # the regression run of the attempt against the development run with the same setting
    regressions = []
    for e in other:
        twin = next(x for x in dev if x['setting']['sha256'] == e['setting']['sha256'])
        same, differ = compare_walks(raw[e['label']], raw[twin['label']])
        regressions.append({'label': e['label'], 'compared_with': twin['label'], 'setting': e['setting']['name'],
                            'code_of_the_regression_run': e['code_state'], 'code_of_the_compared_run': twin['code_state'],
                            'distinct_walks_compared': e['distinct_walks'], 'walks_identical': same, 'walks_differing': differ,
                            'fields_compared': list(COMPARE_KEYS)})

    # the recorder's code check of 1 December 2026
    chk_dir = attempt / 'regression-check-20261201'
    chk_p = chk_dir / 'regr-B52-final-code.json'
    chk = load(chk_p)
    assert chk['setting_sha256'] == sha(base_p)
    assert {k: chk['code_sha256'][k] for k in final_code} == final_code
    assert chk['code_sha256']['g4d_dev.py'] == sha(HERE / 'g4d_dev.py')
    assert all(DEV_FIRST <= int(b[1:]) <= DEV_LAST for b in chk['summary']['per_body'])
    assert all(chk['summary']['per_body'][b]['references'] == reference_assignment(b, pool) for b in chk['summary']['per_body'])
    same, differ = compare_walks(chk, b_raw)
    cs = chk['summary']
    code_check = {
        'what': 'After the time box closed, the recorder ran the development code as committed (commit ' + CODE_COMMIT +
                ') with the first run\'s setting B52 on 8 development bodies and compared every walk with the same walk '
                'of ' + baseline['label'] + ', which ran the first run\'s code. It is a check of the code, made once: '
                'not a development run, not in the attempt register, and used for no choice of a setting.',
        'kind': chk['kind'], 'label': chk['label'], 'note': chk.get('note'),
        'record': {'file': f'regression-check-20261201/{chk_p.name}', 'sha256': sha(chk_p)},
        'log': {'file': 'regression-check-20261201/regr-B52-final-code.log', 'sha256': sha(chk_dir / 'regr-B52-final-code.log')},
        'setting': {'name': chk['setting'].get('name'), 'file': 'G4-SETTING-B52.json', 'sha256': chk['setting_sha256']},
        'code_sha256': {k: chk['code_sha256'][k] for k in ('g4c_control.py', 'g4c_reference.py', 'g4c_track.py', 'g4d_dev.py')},
        'started_utc': chk['started_utc'], 'finished_utc': chk['finished_utc'], 'wall_s': round(chk['wall_s'], 1),
        'cpus': chk['cpus'], 'bodies': cs['bodies'], 'body_ids': body_list(cs['per_body']),
        'walks': cs['walks'], 'distinct_walks': len(chk['walks']), 'walks_lasting': cs['walks_lasting'],
        'walks_passing': cs['walks_passing'], 'bodies_passing_protocol_rule': cs['bodies_passing_protocol_rule'],
        'bodies_passing_repeated_reference_counted_once': cs['bodies_passing_repeated_reference_counted_once'],
        'compared_with': baseline['label'], 'fields_compared': list(COMPARE_KEYS),
        'walks_identical': same, 'walks_differing': differ,
        'result': f'{same} of {len(chk["walks"])} distinct walks are identical to the first run\'s code in every compared field',
        'limits': 'The comparison is with development-body walks of the first run\'s code, not with walks of table '
                  'bodies; no table body was walked. The check ran on 1 December 2026, after the limit of lead '
                  'decision 11 for computing (before 2026-11-29T13:49Z); it changes no result and adds no development run.',
    }

    # numbers of the settings that equal a number of the gate file
    gnum = gate_numbers(gate)
    trivial = {0.0, 1.0}
    equal = []
    for p in sorted((attempt / 'settings').glob('*.json')):
        diff = setting_difference(load(p), base)
        for k, v in diff.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) in gnum and float(v) not in trivial:
                equal.append({'settings_file': p.name, 'setting_key': k, 'value': v, 'gate_entries_with_the_same_number': gnum[float(v)]})
    used_settings = sorted({e['setting']['file'] for e in runs if e['setting']['file']})
    all_settings = sorted(f'settings/{p.name}' for p in (attempt / 'settings').glob('*.json'))

    # diagnostics kept beside the runs
    trace = checksum_list(attempt / 'SHA256SUMS-trace.txt')
    diag = checksum_list(attempt / 'SHA256SUMS-diag.txt')
    trace_walks = sorted({'|'.join(Path(n).stem.split('-')[1:]) for _, n in trace})
    trace_bodies = sorted({w.split('|')[0] for w in trace_walks})
    assert all(DEV_FIRST <= int(b[1:]) <= DEV_LAST for b in trace_bodies)
    assert all(w.split('|')[1] in pool_keys for w in trace_walks)
    series = [n for _, n in diag if n.endswith('.npz')]
    tables = [n for _, n in diag if n.endswith('.jsonl')]

    rec = {
        'schema': 'physics-source-s0-g4d-development',
        'created_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'kind': KIND,
        'what_this_is': 'The record of the further G4 engineering attempt that lead decision 11 allowed inside the G4 '
                        'time box: one entry per development run on development bodies, with the sha256 of each private '
                        'run record. The attempt was interrupted for a reason unrelated to any result (lead decision '
                        '12). All values are simulated values of a muscle-driven body model tracking reference walks '
                        'in a physics engine.',
        'supports_no_claim': NO_CLAIM,
        'authority': {'lead_decision': 11, 'LEAD-DECISIONS.json_sha256_with_decision_11': DECISIONS_FILE_SHA256_WITH_DECISION_11,
                      'limits_of_decision_11': {'engineering_ends_utc': '2026-11-28T20:00Z', 'all_computing_before_utc': '2026-11-29T13:49Z'},
                      'closed_by': 'lead decision 12 (LEAD-DECISIONS.json); outcome of step S0 in S0-OUTCOME.json'},
        'time_span': {'first_run_started_utc': min(e['started_utc'] for e in runs),
                      'last_run_finished_utc': max(e['finished_utc'] for e in runs),
                      'source': 'started_utc and finished_utc of the run records'},
        'inputs': {
            'gate': {'file': 'GATE-THRESHOLDS-P12.json', 'sha256': sha(gate_p), 'judge': 'gate_apply_p12.per_walk',
                     'body_rule': gate['per_walk']['body_passes']},
            'allocation': {'file': 'ALLOCATION.json', 'sha256': sha(alloc_p)},
            'first_run_setting': {'file': 'G4-SETTING-B52.json', 'sha256': sha(base_p)},
            'references': {'folder': 'refs-d7 (private; G4-REFERENCES-D7.json)', 'index_sha256': sha(Path(refs_dir) / 'REFERENCES.json'),
                           'walks': len(pool), 'people': len(people),
                           'people_are_the_18_known_training_people_of_ALLOCATION.json': people == known,
                           'rule': f"walk w of body B takes the reference walk with the smallest sha256('{REF_RULE}|' + body id + '|' + w + '|' + subject code + '|' + author trial index)"},
            'attempt_register': {'file': 'ATTEMPTS.jsonl (private, track folder)', 'sha256': sha(register_p), 'rows': len(rows),
                                 'rows_of_this_attempt': f'{register_rows[0]}-{register_rows[-1]}'},
            'run_records_checksum_list': {'file': 'SHA256SUMS-dev-settings.txt', 'sha256': sha(attempt / 'SHA256SUMS-dev-settings.txt'),
                                          'files': len(sums), 'all_files_match': True},
        },
        'code': {'commit': CODE_COMMIT, 'sha256': {k: sha(HERE / k) for k in CODE_FILES},
                 'first_run_code_sha256': first_code,
                 'note': 'Development code, committed as it stood when the attempt was interrupted. The runs used three '
                         'states of g4c_control.py, g4c_reference.py and g4c_track.py (code_state of each run); only the '
                         'first run\'s state and the last state are committed. g4d_search.py is a search over '
                         'development bodies; the attempt\'s records hold no output of it.'},
        'bodies': {'development': 'B0600-B0663', 'screening_16': screening,
                   'bodies_walked_in_any_run': body_list(all_bodies), 'bodies_walked_in_any_run_n': len(all_bodies),
                   'references_used_in_any_run_n': len(all_refs), 'reference_people_used_in_any_run_n': len({k.split('_')[0] for k in all_refs}),
                   'every_walk_on_a_development_body': True, 'every_reference_among_the_54_training_references': True,
                   'confirmation_B0664_to_B0727': 'no walk', 'table_B0000_to_B0599': 'no walk after the first table run'},
        'counts': {'development_runs': len(dev), 'regression_runs': len(other),
                   'development_runs_on_64_bodies': sum(e['bodies'] == 64 for e in dev),
                   'development_runs_on_16_bodies': sum(e['bodies'] == 16 for e in dev),
                   'regression_runs_on_16_bodies': sum(e['bodies'] == 16 for e in other),
                   'walks_counted_by_the_body_rule': sum(e['walks'] for e in runs),
                   'distinct_walks_simulated': sum(e['distinct_walks'] for e in runs),
                   'runs_by_bodies_passing_protocol_rule': {str(k): v for k, v in sorted(Counter(e['bodies_passing_protocol_rule'] for e in dev).items())}},
        'best_development_run': {'label': best['label'], 'bodies': best['bodies'],
                                 'bodies_passing_protocol_rule': best['bodies_passing_protocol_rule'],
                                 'bodies_passing_repeated_reference_counted_once': best['bodies_passing_repeated_reference_counted_once'],
                                 'runs_with_that_many_bodies_by_the_rule': top,
                                 'reading': 'the highest of 26 development runs, chosen after seeing them; 16 bodies; no confirmation walk was made'},
        'first_run_controller_on_the_development_bodies': {
            'run': baseline['label'], 'setting': 'B52', 'bodies': baseline['bodies'],
            'bodies_passing_protocol_rule': baseline['bodies_passing_protocol_rule'],
            'bodies_passing_repeated_reference_counted_once': baseline['bodies_passing_repeated_reference_counted_once'],
            'passing_bodies': sorted(baseline['passing_bodies']),
            'on_the_16_screening_bodies': base16,
            'note': 'The same walks as the B52 pilot of G4-PILOT.json. The one passing body is not among the 16 screening '
                    'bodies, so on those 16 the first run\'s controller has no passing body; a 16-body run is compared '
                    'with that, not with 1 of 64.'},
        'regression_run_of_the_attempt': regressions,
        'not_done': {'setting_frozen': False, 'plan_record_committed': False, 'confirmation_walks_on_B0664_to_B0727': 0,
                     'table_body_walks_after_the_first_table_run': 0, 'search_outputs': 0,
                     'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0},
        'gate_in_view': 'Every development walk was judged by the frozen plates 1-2 gate when it was run, and the verdicts '
                        'and gate numbers were read before the next settings were written. Scratch diagnosis tools of the '
                        'attempt (kept with the private records, not committed) sorted the logged stances by the gate\'s '
                        'stance-time bounds and by its 1.5 body-weight limit on the stance peak. The counts are therefore '
                        'development numbers, not independent estimates.',
        'constants_check': {
            'prohibition_of_decision_11': PROHIBITION,
            'read': 'every added or changed line of g4c_control.py, g4c_reference.py and g4c_track.py against the first '
                    'run\'s code, the whole of g4d_dev.py and g4d_search.py, and every settings file of the attempt; each '
                    'numeric literal of the added lines and each changed setting value was compared with every number '
                    'of the gate file',
            'found': 'No constant of the controller, the reference builder or the search objective is taken from a gate '
                     'threshold or from a measured force. No measured force is read anywhere in the attempt: the '
                     'reference files hold kinematics only.',
            'force_target': 'body mass x (g + the reference\'s own vertical acceleration of the centre of mass, 3-sample '
                            'moving average), optionally limited by the controller\'s existing upward-acceleration '
                            'setting; shared between the feet over the reference double support, by the reference contact '
                            'events or from the actual touchdown; a foot that touches during reference swing is asked for '
                            'zero force',
            'setting_values_equal_to_a_gate_number': equal,
            'code_defaults_equal_to_a_gate_number': [
                {'file': 'g4c_reference.py', 'constant': 'flat_on', 'value': 0.15, 'is': 'fraction of the stance at which the flat-foot term starts', 'gate_number': 'double support lower bound 0.15 of the stride'},
                {'file': 'g4c_reference.py', 'constant': 'off_v', 'value': 0.3, 'is': 'foot speed in m/s of the lift-off term', 'gate_number': 'double support upper bound 0.3 of the stride'},
                {'file': 'g4c_reference.py', 'constant': 'flat_off', 'value': 0.5, 'is': 'fraction of the stance at which the flat-foot term ends', 'gate_number': 'joint box minimum share 0.5'},
                {'file': 'g4c_reference.py', 'constant': 'heel_deg', 'value': 8.0, 'is': 'foot pitch in degrees at touchdown', 'gate_number': 'minimum steady time 8 s'},
                {'file': 'g4d_search.py', 'constant': 'LEVELS_BW (one of four)', 'value': 0.05, 'is': 'foot load level as a fraction of body weight, in the chatter term', 'gate_number': 'tracking residual limit 0.05 body weights'},
                {'file': 'g4d_search.py', 'constant': 'ends of parameter ranges', 'value': [0.05, 0.15, 0.3, 0.5, 0.6, 0.9, 1.5, 8.0, 20.0], 'is': 'lower or upper ends of the search ranges of controller weights and gains', 'gate_number': 'several bounds with the same digits'},
                {'file': 'g4d_search.py', 'constant': 'E of a failed rollout', 'value': 90.0, 'is': 'joint tracking error in degrees given to a rollout that raised an error', 'gate_number': 'cadence lower bound 90 steps per minute'},
                {'file': 'g4d_search.py', 'constant': 'weights of C and V in the objective', 'value': 0.5, 'is': 'weights of the chatter term and the touchdown-speed term', 'gate_number': 'joint box minimum share 0.5'},
                {'file': 'g4c_control.py', 'constant': 'cosine ramp', 'value': 0.5, 'is': 'the two halves of 0.5 - 0.5 cos(pi x), the ramp that shares the force target between the feet', 'gate_number': 'joint box minimum share 0.5'},
            ],
            'reading_of_the_equal_numbers': 'Each equal number stands for a different quantity with a different unit (a '
                                            'weight, a time, an angle, a foot speed, a range end); none is a force level, '
                                            'a stance time, a cadence, a speed or a double-support share of the walk. They '
                                            'are listed so that a reader can check this reading.',
            'gate_levels_outside_control': 'g4d_dev.py holds LOADED_N = 20 N, the judge\'s loaded-foot level. It is used '
                                           'only to log each walk\'s stance list beside the verdict; it enters no '
                                           'controller, reference or objective.',
            'settings_files': {'all': len(all_settings), 'used_by_a_run': used_settings,
                               'used_only_by_single_diagnostic_walks': sorted(set(all_settings) - set(used_settings))},
        },
        'diagnostics_beside_the_runs': {
            'single_walk_traces': {'files': len(trace), 'distinct_walks': len(trace_walks), 'bodies': trace_bodies,
                                   'what': 'single simulated walks of development bodies on training references, logged at '
                                           '1 ms, made between the runs to look at one walk in detail; they enter no count',
                                   'file_times_utc': '2026-11-28T01:26Z to 02:30Z',
                                   'checksum_list': {'file': 'SHA256SUMS-trace.txt', 'sha256': sha(attempt / 'SHA256SUMS-trace.txt')}},
            'per_walk_series_of_the_baseline_run': {'files': len(series), 'run': baseline['label']},
            'reference_force_tables': {'files': len(tables),
                                       'what': 'for the 16 screening bodies and 4 settings, the total vertical force each '
                                               'reference\'s own kinematics ask for (kinematics only: no physics walk, no force data)',
                                       'file_times_utc': '2026-11-28T02:35Z to 02:40Z'},
            'checksum_list': {'file': 'SHA256SUMS-diag.txt', 'sha256': sha(attempt / 'SHA256SUMS-diag.txt'), 'files': len(diag)},
        },
        'code_check_after_the_time_box': code_check,
        'runs': runs,
    }
    Path(out_p).write_text(json.dumps(rec, indent=1, default=float) + '\n')
    print('runs', len(runs), 'development', len(dev), 'regression', len(other), 'best', best['label'],
          best['bodies_passing_protocol_rule'], 'of', best['bodies'], '| code check', same, 'of', len(chk['walks']))


if __name__ == '__main__':
    main(*sys.argv[1:5])

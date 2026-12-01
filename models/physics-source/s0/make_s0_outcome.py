"""Write S0-OUTCOME.json: the machine-readable outcome of step S0 of protocol version 1.

Usage: python -I make_s0_outcome.py <review verdict json> <out json>

Every number is read from a named record, and block 'sources' gives the sha256
of each record. Each block names its own source. A value worked out here from
two records is marked 'derived'. Nothing is simulated, downloaded or judged by
this script. The verdict of the separate review of the first table run is a
private record of the track and is given by argument: only its sha256, its
counts and sentences quoted from it are written, and every quote is checked
against the file. Every walk value is simulated; no measured value of the test
group is read by this script or by any record it reads.
"""
import collections
import datetime
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.dirname(HERE)

S0_RECORDS = ('FEASIBILITY.json', 'G4-GENERATION-RESULT.json', 'G4-GENERATION-PLAN.json', 'G4-PILOT.json',
              'BODY-PASS-REGISTER.json', 'GENERATORS-PASSED.json', 'G1CAL-PROPER-TRY-PLAN.json',
              'G1CAL-PROPER-TRY.json', 'S0-PART-0F-RECORD.json', 'GATE-THRESHOLDS-P12.json',
              'LEAD-DECISIONS.json', 'G4D-DEVELOPMENT.json', 'G4C-ENGINEERING.json')
PROTOCOL_FILES = ('PROTOCOL.json', 'PROTOCOL.md', 'PROTOCOL-SIMPLE.md', 'ALLOCATION.json')

# sentences of the review that say what a later version needs; each must be found in the verdict file
QUOTES_LATER_VERSION = (
    'Decisions 2, 4, 7 and 8: these need protocol version 2.',
    'BINDING revision 2 cannot carry them, because section 4 limits the binding to seven items and the binding '
    'says it may add no rule.',
    'The G4 controller as built needs version 2 for the same reason.',
    'Decision 3 is partly covered by section 6 ("the committed adapter governs"), but belongs in version 2 too.',
    'As the outcome is no-go and the test group stays sealed, version 2 is only needed if the track resumes; '
    'until then the published negative result must list these as departures.',
    'A further run needs its own plan record committed first.',
    'Any pass from it would be a pass chosen after a judged run, would have to say so, and would still need '
    'version 2.',
    'The one G1-cal try is spent.',
)
QUOTES_PUBLISHED_RESULT = (
    'which controller was actually built, with its halved force caps and a residual that sits at its cap;',
    'that references came from 54 walks;',
    'that 11 bodies passed, or 8 if a repeated reference is counted once;',
    'that this was one run after about 11 of 48 hours;',
    'that the G1-cal objective was length-first;',
    'that the test group is sealed.',
)
QUOTE_MAY_NOT_SAY = "It may not say G4 used up its time box or that the protocol's G4 was the one judged."
QUOTE_BOX = ('The lead must therefore either record that the box is closed early or wait for it to end before '
             'publishing.')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def utc(s):
    """Parse the time stamps of the records ('...T13:49Z', '...T13:49:00Z')."""
    s = s.strip()
    for fmt in ('%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%MZ'):
        try:
            return datetime.datetime.strptime(s, fmt).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            pass
    raise ValueError(s)


def hours(a, b):
    return round((utc(b) - utc(a)).total_seconds() / 3600.0, 2)


def one(pattern, text):
    m = re.findall(pattern, text)
    assert len(m) == 1, (pattern, m)
    return m[0]


def main():
    verdict_path, out = sys.argv[1], sys.argv[2]
    src = {}
    rec = {}
    for name in S0_RECORDS:
        p = os.path.join(HERE, name)
        src[name] = sha(p)
        rec[name] = load(p)
    for name in PROTOCOL_FILES:
        src['../' + name] = sha(os.path.join(UP, name))
    protocol = load(os.path.join(UP, 'PROTOCOL.json'))
    verdict_sha = sha(verdict_path)
    verdict = load(verdict_path)

    F = rec['FEASIBILITY.json']
    R = rec['G4-GENERATION-RESULT.json']
    P = rec['G4-GENERATION-PLAN.json']
    B = rec['BODY-PASS-REGISTER.json']
    GP = rec['GENERATORS-PASSED.json']
    C = rec['G1CAL-PROPER-TRY.json']
    CP = rec['G1CAL-PROPER-TRY-PLAN.json']
    O = rec['S0-PART-0F-RECORD.json']
    G = rec['GATE-THRESHOLDS-P12.json']
    L = rec['LEAD-DECISIONS.json']
    D = rec['G4D-DEVELOPMENT.json']

    # ---- the pins between the records hold
    assert O['outputs_sha256']['FEASIBILITY.json'] == src['FEASIBILITY.json']
    assert F['per_generator']['G4']['run']['result_sha256'] == src['G4-GENERATION-RESULT.json']
    assert F['per_generator']['G1-cal']['result_sha256'] == src['G1CAL-PROPER-TRY.json']
    assert F['gate_thresholds_sha256'] == src['GATE-THRESHOLDS-P12.json'] == R['gate_sha256']
    assert R['allocation_sha256'] == src['../ALLOCATION.json']
    assert L['protocol']['PROTOCOL.json_sha256'] == src['../PROTOCOL.json'] == F['protocol']['PROTOCOL.json_sha256']
    assert L['protocol']['PROTOCOL.md_sha256'] == src['../PROTOCOL.md']
    assert protocol['protocol_version'] == 1 == F['protocol']['version'] == L['protocol']['version']
    decisions = {d['number']: d for d in L['decisions']}
    assert sorted(decisions) == list(range(1, 13)), sorted(decisions)
    d11, d12 = decisions[11], decisions[12]
    assert d12['records']['G4D-DEVELOPMENT.json_sha256'] == src['G4D-DEVELOPMENT.json']
    assert d12['file_before_this_decision']['LEAD-DECISIONS.json_sha256'] == \
        D['authority']['LEAD-DECISIONS.json_sha256_with_decision_11']

    # ---- the rule
    rule_text = G['go_no_go']
    needed = int(one(r'>= (\d+) distinct passing bodies', rule_text))
    cover_pct = int(one(r'covering >= (\d+)% of every factor range', rule_text))
    assert 'else G1-cal once' in rule_text
    assert ('passing_bodies_at_least_%d' % needed) in F['decision']['rules']['G4']

    # ---- G4, the first and only table run
    g4 = F['per_generator']['G4']
    for k in ('walks', 'walks_lasting_12_s', 'walks_passing', 'bodies_passing', 'passing', 'bodies_by_passing_walks',
              'failed_criteria_counts_over_all_walks', 'failed_criteria_counts_over_walks_lasting_12_s',
              'medians_over_walks_lasting_12_s', 'rules'):
        a = g4['run'][k] if k == 'walks' else g4[k]
        assert a == R[k], k
    assert g4['run']['bodies_run'] == R['bodies_run']
    assert [g4['run']['setting_sha256']] == R['setting_sha256'] and [g4['run']['setting']] == R['setting']
    bg = B['generators']['G4']
    assert bg['source_sha256'] == src['G4-GENERATION-RESULT.json']
    assert bg['bodies_passing'] == g4['bodies_passing'] and bg['passing'] == g4['passing']
    by_body = collections.defaultdict(list)
    for w in bg['passing_walks']:
        by_body[w['body']].append(w['reference'])
    assert sum(len(v) for v in by_body.values()) == g4['walks_passing']
    by_rule = sorted(b for b, v in by_body.items() if len(v) >= 2)
    once = sorted(b for b, v in by_body.items() if len(set(v)) >= 2)
    assert by_rule == sorted(g4['passing'])
    only_by_repeat = sorted(set(by_rule) - set(once))
    # bodies that drew one reference for two of their three walks: all three references of a body that did not
    # pass are in the failure register; a passing body's repeat shows among its passing walks, because the
    # controller is deterministic and two walks on one reference are one walk
    fail_rows = bg['failure_register']
    assert len(fail_rows) + len(by_rule) == g4['run']['bodies_run']
    assert not set(r['body'] for r in fail_rows) & set(by_rule)
    repeat_bodies = []
    for r in fail_rows:
        refs = [w.split(':')[0] for w in r['walks']]
        assert len(refs) == 3, r
        if len(set(refs)) < 3:
            repeat_bodies.append(r['body'])
    for b in by_rule:
        if len(set(by_body[b])) < len(by_body[b]):
            repeat_bodies.append(b)
    cov = {k: v['share_of_range'] for k, v in R['coverage'].items()}
    for k, v in g4['coverage_share_of_range'].items():
        assert abs(cov[k] - v) < 1e-4, k
    cov_ok = sorted(k for k, v in cov.items() if v >= cover_pct / 100.0)
    assert cov_ok == sorted(k for k, v in R['coverage'].items() if v['ok'])
    corpus = g4['corpus_over_passing_walks_of_passing_bodies']
    pilot = g4['development_before_the_run']['pilot_64_development_bodies']
    PL = rec['G4-PILOT.json']
    assert PL['plan']['sha256'] == src['G4-GENERATION-PLAN.json']
    for name, row in pilot.items():
        for k in ('walks', 'walks_lasting_12_s', 'walks_passing'):
            assert PL['results'][name][k] == row[k], (name, k)
        assert PL['choice']['passing_bodies'][name] == row['bodies_passing'], name
    caps_note = 'residual force caps halved (3%, 3%, 2.5% of body weight)'
    assert caps_note in json.dumps(rec['G4C-ENGINEERING.json'])

    # ---- G1 and G1-cal
    g1 = F['per_generator']['G1']
    g1_best = re.search(r'best ([\d.]+) s at the 6,000-rollout cap; ([\d.]+) s at 16 times the cap', F['decision']['why'])
    assert g1_best, 'G1 survival sentence'
    g1c = F['per_generator']['G1-cal']
    assert g1c['rollouts'] == C['rollouts_spent'] and g1c['table_bodies_run'] == C['table_bodies_run']
    early_key = 'G1-cal early run (part 0e; reported, not counted)'
    g1e = F['per_generator'][early_key]

    # ---- the time box
    box = P['time_box']
    fbox = F['decision']['g4_time_box']
    assert utc(box['g4_work_began_utc_about']) == utc(fbox['began_utc_about'])
    assert box['protocol_box_days'] == fbox['days']
    box_h = 24.0 * box['protocol_box_days']
    eng_end = one(r'Engineering ends at (\S+Z) at the latest', d11['text'])
    comp_end = one(r'All computing ends before (\S+Z)\.', d11['text'])
    confirm_needed = int(one(r'with at least (\d+) passing bodies by the protocol', d11['text']))
    lim = D['authority']['limits_of_decision_11']
    assert lim == {'engineering_ends_utc': eng_end, 'all_computing_before_utc': comp_end}
    assert utc(comp_end) == utc(box['box_ends_utc_about'])
    span = D['time_span']
    cc = D['code_check_after_the_time_box']
    best = D['best_development_run']
    first = D['first_run_controller_on_the_development_bodies']
    nd = D['not_done']
    assert nd == {'setting_frozen': False, 'plan_record_committed': False, 'confirmation_walks_on_B0664_to_B0727': 0,
                  'table_body_walks_after_the_first_table_run': 0, 'search_outputs': 0,
                  'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0}
    changed = collections.Counter()
    for r in D['runs']:
        if r['role'].startswith('development'):
            for k in r['setting']['differs_from_B52']:
                changed[k] += 1

    for k in ('tracker_kw.w_foot_force', 'tracker_kw.land_soft_w', 'reference_kw.w_zacc', 'tracker_kw.tick_ms'):
        assert changed[k] >= 1, k
    assert any(r['setting']['differs_from_B52'].get('tracker_kw.tick_ms') == 5 for r in D['runs'])
    assert 'g4d_search.py' in D['code']['sha256'] and len(g4['ideas_not_tried']) == 4

    # ---- the test group
    assert O['test_group_bytes_opened'] == 0 and O['reserved_bytes_opened'] == 0 and O['test_group_bound'] is False
    assert d12['state_when_recorded']['test_group_bytes_opened'] == 0
    assert d12['state_when_recorded']['reserved_bytes_opened'] == 0

    # ---- the separate review of the first table run
    vt = verdict['verdict']
    for q in QUOTES_LATER_VERSION + QUOTES_PUBLISHED_RESULT + (QUOTE_MAY_NOT_SAY, QUOTE_BOX):
        assert q in vt, q
    ev = ' '.join(p['evidence'] for p in verdict['problems'])
    rev_repeat = re.search(r'(\d+) of (\d+) bodies drew the same reference for two walks', ev)
    rev_once = re.search(r'Counting a repeated reference once gives (\d+) passing bodies, not (\d+)', ev)
    rev_caps = re.search(r'Force caps are ([\d.]+)%, ([\d.]+)% and ([\d.]+)% of body weight \(protocol: (\d+)%\)', ev)
    rev_at_cap = re.search(r'the residual sits at a cap in a median ([\d.]+)% of control steps', ev)
    rev_onset = re.search(r'plate 2 (\d+)/(\d+) = ([\d.]+) against a maximum of ([\d.]+)', ev)
    rev_refs = re.search(r'S0 drew G4 references from (\d+) walks of (\d+) training people, not the (\d+) walks',
                         ' '.join(p['problem'] for p in verdict['problems']))
    assert rev_repeat and rev_once and rev_caps and rev_at_cap and rev_onset and rev_refs
    assert int(rev_once.group(1)) == len(once) and int(rev_once.group(2)) == len(by_rule)
    assert int(rev_refs.group(1)) == R['reference_pool_walks'] == g4['run']['reference_pool_walks']
    severities = collections.Counter(p['severity'] for p in verdict['problems'])

    steps = [s['id'] for s in protocol['steps']]
    assert steps[0] == 'S0'

    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    out_rec = {
        'schema': 'physics-source-s0-outcome',
        'recorded_utc': now,
        'kind': 'outcome record of step S0. Every walk value in it is simulated: a body model in a physics engine. '
                'No measured value of the test group was read.',
        'what_this_is': 'The outcome of step S0 (feasibility) of the physics-source protocol, version 1, after lead '
                        'decision 12 closed the G4 time box. Each number is copied from the record named beside it; '
                        'the sha256 of every record is in the block sources. This file adds no result and changes no '
                        'earlier record.',
        'protocol': {
            'version': protocol['protocol_version'],
            'PROTOCOL.json_sha256': src['../PROTOCOL.json'],
            'PROTOCOL.md_sha256': src['../PROTOCOL.md'],
            'PROTOCOL-SIMPLE.md_sha256': src['../PROTOCOL-SIMPLE.md'],
            'go_no_go_section': F['protocol']['section'],
            'source': 'PROTOCOL.json; FEASIBILITY.json',
        },
        'outcome': {
            'step': 'S0',
            'result': 'NO-GO for protocol version 1',
            'go_no_go_of_the_feasibility_record': F['decision']['go_no_go'],
            'rule': rule_text,
            'rule_source': 'GATE-THRESHOLDS-P12.json, field go_no_go; PROTOCOL.md section 7.7',
            'passing_bodies_needed': needed,
            'generators_passed': GP['generators_passed'],
            'passing_bodies': F['decision']['passing_bodies'],
            'stop_rule_state': F['decision']['stop_rule_state'],
            'decided_by': 'the one G4 table run, the G1 result and the one G1-cal try, as recorded in '
                          'FEASIBILITY.json at %s; made final by lead decision 12, recorded %s, which closed the G4 '
                          'time box without a further table run' % (F['recorded_utc'], d12['recorded_utc']),
            'steps_after_s0': 'not started',
            'test_group': 'sealed and unread',
            'source': 'FEASIBILITY.json; GENERATORS-PASSED.json; GATE-THRESHOLDS-P12.json; LEAD-DECISIONS.json',
        },
        'g4': {
            'kind': g4['kind'],
            'what': 'muscle-driven tracking of reference walks of the training people; one table run, judged once',
            'pass': g4['pass'],
            'run': g4['run'],
            'bodies_run': g4['run']['bodies_run'],
            'walks': g4['run']['walks'],
            'walks_lasting_12_s': g4['walks_lasting_12_s'],
            'walks_passing': g4['walks_passing'],
            'bodies_by_passing_walks': g4['bodies_by_passing_walks'],
            'body_rule': B['rule'],
            'bodies_passing_protocol_rule': len(by_rule),
            'passing_bodies_protocol_rule': by_rule,
            'bodies_passing_repeated_reference_counted_once': len(once),
            'passing_bodies_repeated_reference_counted_once': once,
            'bodies_passing_only_by_a_repeated_reference': only_by_repeat,
            'repeated_reference': {
                'what': 'the hash rule of the protocol can draw one reference walk for two of the three walks of a '
                        'body; the controller is deterministic, so those two walks are one walk counted twice',
                'bodies_with_a_repeated_reference': len(repeat_bodies),
                'of_bodies': g4['run']['bodies_run'],
                'derived_from': 'BODY-PASS-REGISTER.json: the three references of each body in failure_register, and '
                                'the references of the passing walks of the passing bodies',
                'the_review_counted': '%s of %s' % (rev_repeat.group(1), rev_repeat.group(2)),
                'agrees_with_the_review': [len(repeat_bodies), g4['run']['bodies_run']] ==
                                          [int(rev_repeat.group(1)), int(rev_repeat.group(2))],
            },
            'passing_bodies_needed': needed,
            'rules': g4['rules'],
            'reference_pool_walks': g4['run']['reference_pool_walks'],
            'reference_people_with_a_passing_walk': g4['diagnostics']['reference_people_with_a_passing_walk'],
            'failed_criteria_counts_over_all_walks': g4['failed_criteria_counts_over_all_walks'],
            'failed_criteria_counts_over_walks_lasting_12_s': g4['failed_criteria_counts_over_walks_lasting_12_s'],
            'medians_over_walks_lasting_12_s': g4['medians_over_walks_lasting_12_s'],
            'corpus_over_passing_walks_of_passing_bodies': {
                'rows': corpus['rows'], 'traversals': corpus['traversals'],
                'joint_box_share': corpus['joint_box_share'],
                'onset_rate_per_plate': corpus['onset_rate_per_plate'],
                'onset_rate_ok_per_plate': corpus['onset_rate_ok_per_plate'],
                'criteria': corpus['criteria'], 'pass': corpus['pass'],
            },
            'first_walk_finished_utc': R['timing']['first_finished_utc'],
            'last_walk_finished_utc': R['timing']['last_finished_utc'],
            'core_hours': F['compute_used_core_h']['g4_table_run'],
            'pilot_before_the_run_on_64_development_bodies': pilot,
            'controller_departs_from_the_protocol_text': P['controller']['departures_from_protocol_text'],
            'blocker': g4['blocker'],
            'source': 'FEASIBILITY.json, per_generator.G4; G4-GENERATION-RESULT.json; BODY-PASS-REGISTER.json; '
                      'G4-GENERATION-PLAN.json; G4-PILOT.json',
        },
        'coverage': {
            'what': 'share of each factor range covered by the passing bodies of the G4 table run (simulated bodies)',
            'needed_share_of_every_range': cover_pct / 100.0,
            'share_of_range': cov,
            'factors': len(cov),
            'factors_at_or_above_the_needed_share': len(cov_ok),
            'factors_meeting': cov_ok,
            'factors_not_meeting': sorted(set(cov) - set(cov_ok)),
            'rule_met': g4['rules']['coverage_at_least_%d_percent_of_every_factor_range' % cover_pct],
            'source': 'G4-GENERATION-RESULT.json, coverage',
        },
        'g1': {
            'kind': g1['kind'],
            'pass': g1['pass'],
            'walks_judged': g1['walks_judged'],
            'walks_passing': g1['walks_passing'],
            'failed_criteria_counts': g1['failed_criteria_counts'],
            'bodies_run': g1['bodies_run'],
            'best_survival_s_at_the_rollout_cap': float(g1_best.group(1)),
            'best_survival_s_at_16_times_the_cap': float(g1_best.group(2)),
            'core_hours': g1['compute_core_h'],
            'gate_note': g1['gate_note'],
            'source': 'FEASIBILITY.json, per_generator.G1 and decision.why. That record names its own sources (%s), '
                      'which are private records of the track and are not in the repository.' % g1['source'],
        },
        'g1_cal': {
            'kind': g1c['kind'],
            'pass': g1c['pass'],
            'tries_allowed_by_the_rule': 'once',
            'rollouts': C['rollouts_spent'],
            'rollout_cap': C['cap'],
            'best_rollout_survival_s': g1c['best_rollout_survival_s'],
            'max_survival_any_rollout_s': g1c['max_survival_any_rollout_s'],
            'best_rollout_lasts_12_s': C['best_rollout_lasts_12_s'],
            'per_walk_gate_failed': g1c['per_walk_gate_failed'],
            'nominal_body_passes': C['nominal_body_passes'],
            'table_bodies_run': C['table_bodies_run'],
            'objective': g1c['objective']['J'],
            'limits_stated_in_the_plan': CP['limits'],
            'early_run_reported_not_counted': {
                'rollouts': g1e['rollouts'], 'best_rollout_survival_s': g1e['best_rollout_survival_s'],
                'max_survival_any_rollout_s': g1e['max_survival_any_rollout_s'], 'pass': g1e['pass'],
                'note': g1e['note'],
            },
            'source': 'G1CAL-PROPER-TRY.json; G1CAL-PROPER-TRY-PLAN.json; FEASIBILITY.json, per_generator',
        },
        'generators': {
            'passed': GP['generators_passed'],
            'clean_generators_judged_failed': GP['clean_generators_judged_failed'],
            'not_judged': {k: F['per_generator'][k]['why'] for k in GP['not_judged']},
            'source': 'GENERATORS-PASSED.json; FEASIBILITY.json, per_generator',
        },
        'time_box': {
            'what': 'the two days the protocol gives G4 (section 7.5); lead decision 1 gave G4 the rest of it',
            'began_utc_about': box['g4_work_began_utc_about'],
            'days': box['protocol_box_days'],
            'ends_utc_about': box['box_ends_utc_about'],
            'first_table_run_last_walk_finished_utc': R['timing']['last_finished_utc'],
            'hours_into_the_box_at_that_time_derived': hours(box['g4_work_began_utc_about'], R['timing']['last_finished_utc']),
            'hours_of_the_box': box_h,
            'hours_left_at_the_feasibility_record': fbox['hours_left_at_this_record'],
            'feasibility_record_utc': F['recorded_utc'],
            'decision_11': {
                'recorded_utc': d11['recorded_utc'],
                'allowed': 'one further engineering attempt on development material inside the box, a setting frozen '
                           'in a committed plan record, a confirmation pilot on development bodies B0664 to B0727, '
                           'and one more table run only with at least %d passing bodies of 64 in that pilot'
                           % confirm_needed,
                'engineering_ends_utc': eng_end,
                'all_computing_before_utc': comp_end,
                'confirmation_bodies_needed': confirm_needed,
            },
            'further_attempt': {
                'first_run_started_utc': span['first_run_started_utc'],
                'last_run_finished_utc': span['last_run_finished_utc'],
                'hours_into_the_box_at_the_last_run_derived': hours(box['g4_work_began_utc_about'], span['last_run_finished_utc']),
                'stopped': 'the work was interrupted for a reason unrelated to any result (the lead\'s statement, '
                           'decision 12); the run records show only that no run exists after the last one',
                'setting_frozen': nd['setting_frozen'],
                'plan_record_committed': nd['plan_record_committed'],
                'confirmation_walks_on_B0664_to_B0727': nd['confirmation_walks_on_B0664_to_B0727'],
                'table_body_walks_after_the_first_table_run': nd['table_body_walks_after_the_first_table_run'],
            },
            'closed_by': {
                'lead_decision': 12,
                'recorded_utc': d12['recorded_utc'],
                'how': 'work resumed on 1 December 2026, after both limits of decision 11 had passed; the limits are '
                       'applied as written and are not extended; no setting had been frozen and no confirmation or '
                       'table walk had been made, so the first table run\'s result stands',
                'settles': d12['settles'],
            },
            'not_used_up': 'the box was not used up by work: the last run of the attempt finished %.2f hours into '
                           'the %d-hour box, and the rest of the box passed with no run'
                           % (hours(box['g4_work_began_utc_about'], span['last_run_finished_utc']), int(box_h)),
            'code_check_after_the_box': {
                'started_utc': cc['started_utc'], 'finished_utc': cc['finished_utc'], 'wall_s': cc['wall_s'],
                'bodies': cc['bodies'], 'distinct_walks': cc['distinct_walks'],
                'walks_identical_to_the_first_run_code': cc['walks_identical'],
                'what': 'one run of the committed development code with the first run\'s setting on development '
                        'bodies, made after decision 11\'s limit for computing and before decision 12 was recorded, '
                        'to check that the code gives the same walks as the first run\'s code. It is not a '
                        'development run, was used for no choice and changes no result.',
            },
            'source': 'G4-GENERATION-PLAN.json, time_box; G4-GENERATION-RESULT.json, timing; FEASIBILITY.json, '
                      'decision.g4_time_box; LEAD-DECISIONS.json, decisions 1, 11 and 12; G4D-DEVELOPMENT.json',
        },
        'development_attempt': {
            'kind': D['kind'],
            'supports_no_claim': D['supports_no_claim'],
            'development_runs': D['counts']['development_runs'],
            'regression_runs': D['counts']['regression_runs'],
            'development_runs_on_64_bodies': D['counts']['development_runs_on_64_bodies'],
            'development_runs_on_16_bodies': D['counts']['development_runs_on_16_bodies'],
            'development_runs_by_bodies_passing_protocol_rule': D['counts']['runs_by_bodies_passing_protocol_rule'],
            'best_development_run': {k: best[k] for k in ('label', 'bodies', 'bodies_passing_protocol_rule',
                                                          'bodies_passing_repeated_reference_counted_once', 'reading')},
            'first_run_controller_on_the_development_bodies': {
                'bodies': first['bodies'],
                'bodies_passing_protocol_rule': first['bodies_passing_protocol_rule'],
                'bodies_passing_repeated_reference_counted_once': first['bodies_passing_repeated_reference_counted_once'],
                'on_the_16_screening_bodies_bodies_passing_protocol_rule':
                    first['on_the_16_screening_bodies']['bodies_passing_protocol_rule'],
            },
            'setting_keys_changed_from_the_first_run_setting': dict(sorted(changed.items())),
            'code_commit': D['code']['commit'] if 'commit' in D['code'] else d12['records']['development_code_commit'],
            'enters_the_outcome': False,
            'source': 'G4D-DEVELOPMENT.json',
        },
        'test_group': {
            'state': 'sealed and unread',
            'feasibility_record': F['decision']['test_group'],
            'bound': O['test_group_bound'],
            'test_group_bytes_opened': O['test_group_bytes_opened'],
            'reserved_bytes_opened': O['reserved_bytes_opened'],
            'at_decision_12': {'test_group_bytes_opened': d12['state_when_recorded']['test_group_bytes_opened'],
                               'reserved_bytes_opened': d12['state_when_recorded']['reserved_bytes_opened']},
            'in_the_development_attempt': {'test_group_bytes_opened': nd['test_group_bytes_opened'],
                                           'reserved_bytes_opened': nd['reserved_bytes_opened']},
            'source': 'S0-PART-0F-RECORD.json; FEASIBILITY.json; LEAD-DECISIONS.json, decision 12; '
                      'G4D-DEVELOPMENT.json, not_done',
        },
        'steps_after_s0': {
            'steps_of_the_protocol': steps,
            'not_started': steps[1:],
            'schedule_in_the_feasibility_record': F['eta']['state'],
            'corpus_in_the_feasibility_record': F['eta']['S2_corpus']['state'],
            'weights_trained_in_the_part_that_made_the_feasibility_record': O['weights_trained_in_this_part'],
            'downloads_in_that_part': O['downloads_in_this_part'],
            'source': 'PROTOCOL.json, steps; FEASIBILITY.json, eta; S0-PART-0F-RECORD.json',
        },
        'review_of_the_first_table_run': {
            'what': 'the verdict of a separate reviewer on the first table run and its records, given before '
                    'decision 11. A private record of the track, not in the repository; it is given here by its '
                    'sha256, and the sentences below are quoted from it.',
            'sha256': verdict_sha,
            'pass': verdict['pass'],
            'problems': len(verdict['problems']),
            'problems_by_severity': dict(severities),
            'a_later_version_needs': list(QUOTES_LATER_VERSION),
            'on_the_time_box': QUOTE_BOX,
            'the_published_negative_result_must_say': list(QUOTES_PUBLISHED_RESULT),
            'the_published_negative_result_may_not_say': QUOTE_MAY_NOT_SAY,
            'numbers_the_review_gives': {
                'force_caps_percent_of_body_weight': [float(rev_caps.group(i)) for i in (1, 2, 3)],
                'force_cap_of_the_protocol_percent_of_body_weight': float(rev_caps.group(4)),
                'median_share_of_control_steps_with_the_residual_at_a_cap_in_passing_walks_percent':
                    float(rev_at_cap.group(1)),
                'reference_walks_used': int(rev_refs.group(1)),
                'reference_walks_the_binding_lists': int(rev_refs.group(3)),
                'bodies_with_a_repeated_reference': '%s of %s' % (rev_repeat.group(1), rev_repeat.group(2)),
                'passing_bodies_with_a_repeated_reference_counted_once': int(rev_once.group(1)),
                'plate_2_onsets_per_traversal': '%s/%s = %s against a maximum of %s' % rev_onset.groups(),
                'note': 'these are the reviewer\'s numbers, simulated values included. The halved force caps are '
                        'also in G4C-ENGINEERING.json ("%s"). The share of control steps with the residual at a '
                        'cap is the reviewer\'s own count and is in no committed record.' % caps_note,
            },
            'state_now': 'the time box is closed (lead decision 12), so the condition of the review on the unused '
                         'box is settled; the departures the review lists apply to any published text of this '
                         'outcome, and a later attempt is a new protocol version with its own admission',
        },
        'earlier_records_not_rewritten': {
            'FEASIBILITY.json': 'its g4_time_box block gives the box as it stood at %s (%.1f hours left, not used by '
                                'that record). The block is dated and is not false; the file is pinned by '
                                'S0-PART-0F-RECORD.json and is not changed. Its list ideas_not_tried is as of the '
                                'same time. Development runs of the later attempt then tried per-foot force rows '
                                '(w_foot_force), a soft-landing term (land_soft_w), other values of the reference '
                                'vertical-acceleration weight (w_zacc) and a 5 ms control tick (tick_ms); a search '
                                'over several development bodies was written (g4d_search.py) and produced no '
                                'output. All of that is development only.'
                                % (fbox['recorded_utc'], fbox['hours_left_at_this_record']),
            'S0-PART-0F-RECORD.json': 'describes the same state at the same time and is not changed',
            'LEAD-DECISIONS.json': 'decisions 1 to 11 are unchanged; decision 12 was appended',
            'GATE-THRESHOLDS-P12.json': 'not changed; the judge is not changed',
        },
        'lead_decisions': {
            'file': 'LEAD-DECISIONS.json',
            'sha256_with_decision_12': src['LEAD-DECISIONS.json'],
            'decisions': len(L['decisions']),
            'decision_12_recorded_utc': d12['recorded_utc'],
        },
        'sources': dict(sorted(src.items())),
    }
    text = json.dumps(out_rec, indent=1, default=float) + '\n'
    # no path of the machine that wrote the record goes into it
    for bad in (os.path.expanduser('~'), os.path.dirname(os.path.abspath(verdict_path))):
        assert bad not in text, 'a local path is in the record'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(text)
    print(json.dumps({
        'out': os.path.basename(out), 'sha256': sha(out), 'recorded_utc': now,
        'g4': [len(by_rule), len(once), needed], 'only_by_repeat': only_by_repeat,
        'repeat_bodies': len(repeat_bodies), 'coverage_ok': len(cov_ok), 'review_sha256': verdict_sha,
    }, indent=1))


if __name__ == '__main__':
    main()

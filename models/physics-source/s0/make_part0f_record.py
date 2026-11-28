"""S0 part 0f outputs: FEASIBILITY.json, BODY-PASS-REGISTER.json, GENERATORS-PASSED.json and S0-PART-0F-RECORD.json,
assembled from the G4 table-body run (G4-GENERATION-RESULT.json and the per-body records), the G1-cal proper try
(G1CAL-PROPER-TRY.json) and the earlier part records. Standard library only. No data file is read.

The part 0e versions of the three records are kept unchanged in logs/part0e (they said "not decided").

Usage: python3 -I make_part0f_record.py <PROTOCOL.json> <recorded utc, e.g. 2026-11-28T01:00:00Z>
"""
import hashlib
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE / 'logs'
BOX_BEGAN = '2026-11-27T13:49:00Z'
BOX_DAYS = 2
RUN_STARTED = '2026-11-27T23:55:45Z'      # the launcher's clock when the table run began
LANES = 8


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def utc(s):
    return datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def dumps(obj, one_line=('failure_register', 'passing', 'passing_walks')):
    """indent=1, but every element of the lists named in one_line stays on one line."""
    held = {}

    def walk(o, key=None):
        if isinstance(o, dict):
            return {k: walk(v, k) for k, v in o.items()}
        if isinstance(o, list):
            if key in one_line:
                out = []
                for x in o:
                    tag = f'@@{len(held)}@@'
                    held[tag] = json.dumps(x)
                    out.append(tag)
                return out
            return [walk(x) for x in o]
        return o

    s = json.dumps(walk(obj), indent=1)
    for tag, text in held.items():
        s = s.replace(f'"{tag}"', text)
    return s + '\n'


def share(a, b):
    return None if not b else round(a / b, 4)


def run_diagnostics(recs, factors):
    """Counts over the walks of the table-body run (simulated values only)."""
    walks = [(r, w) for r in recs for w in r['walks']]
    full = [(r, w) for r, w in walks if 'error' not in w and w.get('fell_at_s') is None]
    by_tercile = {}
    for j, name in enumerate(factors):
        rows = []
        for t in range(3):
            lo, hi = t / 3, (t + 1) / 3
            sub = [(r, w) for r, w in walks if lo <= r['body']['u'][j] < hi or (t == 2 and r['body']['u'][j] == 1.0)]
            subb = {r['body_id']: r for r, _ in sub}
            rows.append({'u': f'{lo:.2f}-{hi:.2f}', 'walks': len(sub),
                         'lasting_12_s': share(sum(w.get('fell_at_s') is None and 'error' not in w for _, w in sub), len(sub)),
                         'passing': share(sum(w['gate_pass'] for _, w in sub), len(sub)),
                         'bodies': len(subb), 'bodies_passing': sum(r['body_pass'] for r in subb.values())})
        by_tercile[name] = rows
    by_person = {}
    for r, w in walks:
        p = by_person.setdefault(w['reference']['subject_code'], {'walks': 0, 'lasting_12_s': 0, 'passing': 0})
        p['walks'] += 1
        p['lasting_12_s'] += int(w.get('fell_at_s') is None and 'error' not in w)
        p['passing'] += int(w['gate_pass'])
    n_fail = [len(w.get('gate_failed') or []) for _, w in full]
    what_if = {}
    for ignored in (('peak_force',), ('peak_force', 'stance_time'), ('peak_force', 'stance_time', 'cadence'),
                    ('peak_force', 'stance_time', 'cadence', 'double_support')):
        what_if['leaving out ' + ', '.join(ignored)] = sum(
            sum(set(w.get('gate_failed') or []) <= set(ignored) for w in r['walks']) >= 2 for r in recs)

    def q(key, sub, qs=(0.05, 0.25, 0.5, 0.75, 0.95)):
        v = sorted(w['gate_numbers'][key][sub] if sub else w['gate_numbers'][key] for _, w in full
                   if w['gate_numbers'].get(key) is not None)
        return [round(v[min(len(v) - 1, int(p * len(v)))], 4) for p in qs] if v else None

    return {'walks': len(walks), 'walks_that_fell': len(walks) - len(full), 'walks_lasting_12_s': len(full),
            'walks_lasting_12_s_by_number_of_failed_criteria': {str(k): n_fail.count(k) for k in sorted(set(n_fail))},
            'quantiles_5_25_50_75_95_over_walks_lasting_12_s': {
                'stance_peak_median_bw (limit 1.00-1.30)': q('stance_peak_bw', 'median'),
                'stance_peak_p99_bw (limit 1.50)': q('stance_peak_bw', 'p99'),
                'cadence_steps_min': q('cadence_steps_min', None), 'speed_m_s': q('speed_m_s', None),
                'double_support_median (limit 0.15-0.30)': q('double_support_median', None),
                'residual_force_rms_bw (limit 0.05)': q('residual_force_rms_bw', None)},
            'bodies_with_2_walks_that_fail_nothing_else_reported_only': {
                'note': 'arithmetic on the recorded failures, not a gate result: how many bodies would have 2 walks without a failed '
                        'criterion if the named criteria were left out. The rule needs 128 with every criterion kept.',
                **what_if},
            'by_third_of_each_factor_range': by_tercile,
            'by_reference_person': {k: by_person[k] for k in sorted(by_person)},
            'reference_people_with_a_passing_walk': sum(v['passing'] > 0 for v in by_person.values())}


def main(proto_p, recorded):
    proto_sha = sha(proto_p)
    gate_sha = sha(HERE / 'GATE-THRESHOLDS-P12.json')
    old = {f: L / 'part0e' / f for f in ('FEASIBILITY.json', 'BODY-PASS-REGISTER.json', 'GENERATORS-PASSED.json')}
    feas0 = load(old['FEASIBILITY.json'])
    reg0 = load(old['BODY-PASS-REGISTER.json'])
    res = load(HERE / 'G4-GENERATION-RESULT.json')
    plan = load(HERE / 'G4-GENERATION-PLAN.json')
    pilot = load(HERE / 'G4-PILOT.json')
    eng = load(HERE / 'G4C-ENGINEERING.json')
    unit = load(L / 'feasibility/UNIT-COSTS.json')
    rec0d = load(HERE / 'S0-PART-0D-RECORD.json')
    lead = load(HERE / 'LEAD-DECISIONS.json')
    recs = [load(p) for p in sorted((L / 'g4gen/run/bodies').glob('B*.json'))]
    assert len(recs) == res['bodies_run'] == 600 and res['gate_sha256'] == gate_sha and not res['bodies_without_record']
    assert res['setting'] == [pilot['choice']['chosen']] and res['setting_sha256'] == [pilot['frozen_for_the_protocol_run']['setting_sha256']]
    assert res['code_sha256'] == pilot['frozen_for_the_protocol_run']['code_sha256'] and res['code_sha256_same_for_every_body']
    assert sha(HERE / 'g4_register.py') == pilot['frozen_for_the_protocol_run']['g4_register.py_sha256']
    g4_pass = bool(res['g4_passes'])
    diag = run_diagnostics(recs, list(res['coverage']))

    g1c_p = HERE / 'G1CAL-PROPER-TRY.json'
    g1c = load(g1c_p) if g1c_p.exists() else None
    assert g4_pass or g1c is not None, 'G4 failed: the G1-cal proper try must exist before this record'
    g1c_pass = bool(g1c and g1c['nominal_body_passes'])
    plan_utc = load(HERE / 'G1CAL-PROPER-TRY-PLAN.json')['written_utc']
    early = sum(r['finished_utc'] <= plan_utc for r in recs)
    early_pass = sum(r['body_pass'] for r in recs if r['finished_utc'] <= plan_utc)
    if g1c:
        gens = [json.loads(x) for x in (L / 'g1cal2/nominal/gens.jsonl').read_text().splitlines()]
        g1c_max_t = max(g['gen_max_t_s'] for g in gens)
        assert sha(HERE / 'g1cal2_search.py') == load(HERE / 'G1CAL-PROPER-TRY-PLAN.json')['code_sha256']['g1cal2_search.py']
    assert not g1c_pass, 'the G1-cal nominal body passed: bodies B0000-B0127 must run before this record'
    assert not g4_pass, 'G4 passed: G3c must run before this record'

    box_end = utc(BOX_BEGAN).timestamp() + BOX_DAYS * 86400
    box_left_h = round((box_end - utc(recorded).timestamp()) / 3600, 1)
    n_pass, n_walk_pass = res['bodies_passing'], res['walks_passing']
    cov = res['coverage']
    cov_ok = [k for k, v in cov.items() if v['ok']]
    fc12 = res['failed_criteria_counts_over_walks_lasting_12_s']
    top = sorted(((v, k) for k, v in fc12.items() if v), reverse=True)
    body_wall = [r['wall_s'] for r in recs]
    walk_wall = [w['wall_s'] for r in recs for w in r['walks'] if 'wall_s' in w]
    run_wall_s = utc(res['timing']['last_finished_utc']).timestamp() - utc(RUN_STARTED).timestamp()
    g4_core_h = sum(body_wall) / 3600
    pilot_core_h = sum(v['timing']['body_wall_s_sum'] for v in pilot['results'].values()) / 3600
    g1c_core_h = (g1c['rollout_core_s'] / 3600) if g1c else 0.0

    u64 = unit['forecaster']['by_width']['64']['fit_4000_updates_s']
    u24 = unit['forecaster']['by_width']['24']['fit_4000_updates_s']
    u128 = unit['forecaster']['by_width']['128']['fit_4000_updates_s']
    tree_fit = unit['trees']['regressor_fit_s'] + unit['trees']['classifier_fit_s']
    s3_neural_h = 3 * (100 * u64 + 20 * u24 + 20 * u128 + 20 * u64) / 3600
    s3_tree_h = (320 * tree_fit / 2) / 3600 * 5
    s4_h = (375 * u64 / 3600, 375 * u128 / 3600)
    cr_emg_h = rec0d['cr_emg']['timing']['corpus_projection_at_this_rate']['G4']['core_hours']
    myogen_spent_h = round(rec0d['compute_part_0d']['myogen_core_s_upper_bound'] / 3600, 1)
    total_lo = g4_core_h + cr_emg_h + s3_neural_h + s3_tree_h + s4_h[0]
    total_hi = g4_core_h + cr_emg_h + s3_neural_h + s3_tree_h + s4_h[1]

    wi = diag['bodies_with_2_walks_that_fail_nothing_else_reported_only']
    sp = diag['by_third_of_each_factor_range']['speed_factor']
    g4_text = (f"G4 (muscle-driven tracking of training-people walks, setting {res['setting'][0]}) was run once on the 600 table bodies "
               f"B0000-B0599 with 3 walks of 12 s each: {res['walks_lasting_12_s']} of {res['walks']} walks last 12 s, {n_walk_pass} walks pass "
               f"the per-walk gate, and {n_pass} bodies pass (at least 2 of 3 walks); the rule needs 128. The passing bodies cover at least "
               f"80% of the range for {len(cov_ok)} of the 10 factors. Among walks that last, the criteria that fail most often are "
               f"{top[0][1]} ({top[0][0]} walks), {top[1][1]} ({top[1][0]}) and {top[2][1]} ({top[2][0]}).")
    g1c_text = ('' if not g1c else
                f" The one proper G1-cal try (objective recorded first: rollout length, then speed, effort and the gate targets among rollouts of "
                f"equal length) spent {g1c['rollouts_spent']} rollouts on the nominal body: the best rollout lasts {g1c['best_rollout'].get('t_s')} s "
                f"(longest of any rollout {g1c_max_t} s) and does not pass the per-walk gate, so no table body was started.")
    decision = {
        'go_no_go': 'no-go: negative feasibility result (PROTOCOL.md 7.7 stop rule)',
        'why': ('No clean generator passes the frozen plates 1-2 gate. ' + g4_text + ' G1 (3D reflex walking, CMA-ES) never walks on the '
                'nominal body (best 3.1 s at the 6,000-rollout cap; 4.18 s at 16 times the cap), so no G1 body can start.' + g1c_text +
                ' By the stop rule the work stops here, the test group stays sealed, and the negative feasibility result is to be published.'),
        'stop_rule_state': {
            'G4': f'fails: {n_pass} passing bodies of 600 (rule: at least 128), one run inside its time box',
            'G1': 'fails (part 0c): the nominal body never walks, no body solved',
            'G1-cal': ('fails: the one proper try (lead decision 2) does not walk the nominal body for 12 s' if g1c else 'not run'),
            'G1-cal early run (part 0e)': 'reported, not counted (lead decision 2)',
            'G3c': 'not run: it runs only if G4 passes',
            'result': 'the work stops; the test group stays sealed; the negative feasibility result is published by the lead'},
        'generators_passed': [],
        'passing_bodies': {'G4': n_pass, 'G1': 0, 'G1-cal': 0},
        'rules': {'G4': res['rules']},
        'test_group': 'sealed (not bound; no byte opened)',
        'g4_time_box': {'began_utc_about': BOX_BEGAN, 'days': BOX_DAYS, 'recorded_utc': recorded, 'hours_left_at_this_record': box_left_h,
                        'note': ('the G4 run that the rules were applied to was run once, as its plan says. Time is left in the box. A further '
                                 'G4 run with a changed controller would be a separate run with its own plan record written first '
                                 '(G4-GENERATION-PLAN.json, later_runs); whether the box is used for one before the negative result is published '
                                 'is the lead\'s decision. This record does not use it.')},
        'for_the_lead_and_the_separate_reviewer': [
            'whether the rest of the G4 time box is used for a further G4 run (own plan record first) before the negative result is published',
            'the G4 controller departs from the protocol text (bounded least squares with foot-placement feedback instead of joint PD plus static optimisation; residual caps at half the protocol caps): G4-GENERATION-PLAN.json',
            'the S0 run draws its references from the 54 walks of the 18 known training people; the binding lists 159 candidate walks',
            'the corrected G1-cal objective is strictly rollout length first, so the gate targets act only among rollouts of equal length (G1CAL-PROPER-TRY-PLAN.json, limits)',
            'the negative result needs its public text in both editions (lead)']}

    g4 = {'kind': 'simulated, reference-tracking', 'licence': 'clean', 'judged': True, 'pass': g4_pass,
          'run': {'bodies': res['bodies'], 'bodies_run': res['bodies_run'], 'walks': res['walks'], 'walk_s': 12,
                  'setting': res['setting'][0], 'setting_sha256': res['setting_sha256'][0], 'mujoco': res['mujoco'],
                  'reference_pool_walks': res['reference_pool_walks'], 'plan': 'G4-GENERATION-PLAN.json', 'pilot': 'G4-PILOT.json',
                  'result': 'G4-GENERATION-RESULT.json', 'result_sha256': sha(HERE / 'G4-GENERATION-RESULT.json')},
          'walks_lasting_12_s': res['walks_lasting_12_s'], 'walks_passing': n_walk_pass,
          'bodies_by_passing_walks': res['bodies_by_passing_walks'], 'bodies_passing': n_pass, 'passing': res['passing'],
          'rules': res['rules'], 'coverage_share_of_range': {k: round(v['share_of_range'], 4) for k, v in cov.items()},
          'failed_criteria_counts_over_all_walks': res['failed_criteria_counts_over_all_walks'],
          'failed_criteria_counts_over_walks_lasting_12_s': fc12,
          'only_failed_criterion_counts': res['only_failed_criterion_counts'],
          'medians_over_walks_lasting_12_s': res['medians_over_walks_lasting_12_s'],
          'corpus_over_passing_walks_of_passing_bodies': res['corpus_over_passing_walks_of_passing_bodies'],
          'corpus_over_all_passing_walks_reported_only': res['corpus_over_all_passing_walks_reported_only'],
          'diagnostics': diag,
          'development_before_the_run': {
              'nominal_body': eng['stop_statement'],
              'pilot_64_development_bodies': {s: {k: v[k] for k in ('walks', 'walks_lasting_12_s', 'walks_passing', 'bodies_passing')}
                                              for s, v in pilot['results'].items()},
              'chosen': pilot['choice']['chosen'], 'decided_by': pilot['choice']['decided_by']},
          'blocker': (f"three things together. {diag['walks_that_fell']} of {res['walks']} walks fall before 12 s. Among the "
                      f"{res['walks_lasting_12_s']} walks that last, the stance peak force is outside its limit for {fc12['peak_force']} "
                      '(the tracked walks land harder than the gate allows: median stance peak 1.00-1.30 body weights and 99th percentile '
                      f"at most 1.50), the stance time for {fc12['stance_time']} and the cadence for {fc12['cadence']}. Leaving out the "
                      f"peak-force criterion alone would give {wi['leaving out peak_force']} bodies with 2 walks that fail nothing else, "
                      'still under 128 (diagnostics; arithmetic, not a gate result). The falls grow with the walking-speed factor: '
                      f"{sp[0]['lasting_12_s']:.0%} of the walks last in the lowest third of the speed factor and {sp[2]['lasting_12_s']:.0%} "
                      'in the highest third.'),
          'ideas_not_tried': ['per-foot force rows or a compliant landing term in the least-squares solve',
                              'a joint search of the reference vertical-acceleration weight with the controller weights',
                              'a 1 ms inner loop or implicit damping for the toe and subtalar joints',
                              'a search objective evaluated on several bodies of the development part of the table instead of the nominal body alone']}
    per_generator = {
        'G4': g4,
        'G1': {**feas0['per_generator']['G1'],
               'gate_note': 'judged in part 0e with the plates 1-4 gate file; all 9 walks fail the no-fall criterion, which does not depend on the plates'},
        'G1-cal': ({'kind': 'simulated, generated, calibrated', 'licence': 'clean', 'judged': True, 'pass': False,
                    'plan': 'G1CAL-PROPER-TRY-PLAN.json', 'result': 'G1CAL-PROPER-TRY.json', 'result_sha256': sha(g1c_p),
                    'objective': g1c['objective_corrected'], 'rollouts': g1c['rollouts_spent'], 'chosen_mapping': g1c['chosen_mapping'],
                    'restarts': g1c['restarts'], 'best_J': g1c['best_J'], 'best_rollout_survival_s': g1c['best_rollout'].get('t_s'),
                    'best_rollout_quality_Q': g1c['best_rollout'].get('Q'), 'max_survival_any_rollout_s': g1c_max_t,
                    'best_rollout_lasts_12_s': g1c['best_rollout_lasts_12_s'], 'per_walk_gate_failed': g1c['per_walk_gate'].get('failed'),
                    'nominal_body_passes': g1c['nominal_body_passes'], 'table_bodies_run': 0, 'compute_core_s': g1c['rollout_core_s'],
                    'wall_s': g1c['wall_s']} if g1c else {'judged': False, 'why': 'G4 passed'}),
        'G1-cal early run (part 0e; reported, not counted)': feas0['per_generator']['G1-cal'],
        'G3c': {'judged': False, 'why': 'runs only if G4 passes (protocol 7.5, lead decision 10); G4 did not pass, so no G3c walk was made',
                'engine_port_to_MuJoCo_4.0.1': 'not started'},
        'G3f': {'judged': False, 'why': 'driven by the G4 tracker; private, scores only; not run'},
        'G2': {'judged': False, 'why': 'outside the go/no-go (lead decision 9)'},
        'SLIP': feas0['per_generator']['SLIP'],
        'reported_not_generators': feas0['per_generator']['reported_not_generators']}

    emg = {'CR-EMG': {'state': 'frozen and accepted (lead decision 6)', 'file': 'cr_emg.py', 'sha256': rec0d['cr_emg']['sha256'],
                      'spectral_offset': 'reported, not tuned: simulated median frequency 86-100 Hz against measured 66-94 Hz (part 0d)',
                      'run_on_a_corpus': 'no: no generator corpus exists',
                      'cpu_s_per_walk_second_12_channels': rec0d['cr_emg']['timing']['cpu_s_per_walk_second_12_channels_median']},
           'MyoGen': {'state': 'timing only (part 0d); private, scores only (AGPL-3.0-or-later)',
                      'cap': 'at most 25 core-hours in total, 6 MUAP sets (lead decision 5)',
                      'core_h_spent_upper_bound': myogen_spent_h, 'core_h_left_under_the_cap': round(25 - myogen_spent_h, 1),
                      'muap_sets_made_for_the_corpus': 0, 'spike_trains_timed': False,
                      'note': 'the spike-train timing was due before S2; with the no-go there is no S2, so it was not run and no further MyoGen core-hour was spent in this part'}}

    eta = {'state': 'not scheduled: the go/no-go is no-go. The numbers below say what S2-S5 would cost if a clean generator passed.',
           'basis': f'measured unit costs; {LANES} single-thread lanes on CPUs 16-23 through the shared slot files; core-hours are single-thread CPU time',
           'S2_corpus': {'state': 'blocked: no generator passed',
                         'G4_table_run_measured': {'bodies': 600, 'walks': 1800, 'core_h': round(g4_core_h, 2),
                                                   'core_s_per_body_median': round(statistics.median(body_wall), 1),
                                                   'core_s_per_walk_median': round(statistics.median(walk_wall), 1),
                                                   'started_utc': RUN_STARTED, 'wall_h_8_lanes': round(run_wall_s / 3600, 2),
                                                   'share_of_walks_passing': share(n_walk_pass, res['walks']),
                                                   'share_of_bodies_passing': share(n_pass, 600),
                                                   'note': ('at the measured share of passing bodies the whole 1,024-body table would give '
                                                            f'about {round(1024 * n_pass / 600)} passing bodies; the protocol gives G4 the bodies '
                                                            'B0000-B0599 only')},
                         'CR_EMG_on_1800_walks': {'core_h': cr_emg_h, 'wall_h_8_lanes': round(cr_emg_h / LANES, 2)},
                         'virtual_lab_windows': {'core_h': round(1800 * 3 * unit['virtual_lab_and_task_code']['s_per_traversal'] / 3600, 3)},
                         'G1_or_G1-cal_if_it_walked': feas0['eta']['S2_corpus']['G1_if_it_walked'],
                         'MyoGen': f'at most {round(25 - myogen_spent_h, 1)} core-h left under the cap; spike trains not timed'},
           'S3_inner_folds': {'neural_fits': 480, 'core_h_neural': round(s3_neural_h, 2), 'tree_fits': 320, 'core_h_trees_upper': round(s3_tree_h, 2),
                              'wall_h_8_lanes': round((s3_neural_h + s3_tree_h) / LANES, 2), 'note': feas0['eta']['S3_inner_folds']['note']},
           'S4_final_fits': {'fits': 375, 'core_h_range_width_64_to_128': [round(s4_h[0], 2), round(s4_h[1], 2)],
                             'wall_h_8_lanes': [round(s4_h[0] / LANES, 2), round(s4_h[1] / LANES, 2)]},
           'S5_test': feas0['eta']['S5_test'],
           'critical_path': ('a clean generator that passes the gate. Compute is not the limit: the whole G4 table run took '
                             f'{round(run_wall_s / 60)} min on 8 lanes, and S2-S5 with a G4-sized corpus would need about {total_lo:.0f}-{total_hi:.0f} '
                             'core-hours without MyoGen.')}

    feas = {'schema': 'physics-source-feasibility-v1', 'recorded_utc': recorded,
            'protocol': {'version': 1, 'PROTOCOL.json_sha256': proto_sha, 'section': '7.7 go/no-go and 12 steps'},
            'gate_thresholds_file': 'GATE-THRESHOLDS-P12.json', 'gate_thresholds_sha256': gate_sha,
            'lead_decisions': {'file': 'LEAD-DECISIONS.json', 'sha256': sha(HERE / 'LEAD-DECISIONS.json'), 'recorded_utc': lead['recorded_utc']},
            'scope': 'S0: simulation and the 18 known training people only; no test-group, reserved or evaluation byte opened; the test group is not bound',
            'supersedes': {'what': 'the part 0e records, which said "not decided"', 'kept_at': 'logs/part0e',
                           'sha256': {f: sha(p) for f, p in old.items()}},
            'decision': decision, 'per_generator': per_generator, 'simulated_emg_status': emg,
            'variant_K': {**feas0['variant_K'], 'lead_decision_8': 'lag 160 ms'},
            'measured_unit_costs': {**feas0['measured_unit_costs'],
                                    'g4_table_run_core_s_per_walk_median': round(statistics.median(walk_wall), 2),
                                    'g4_table_run_core_s_per_body_median': round(statistics.median(body_wall), 2),
                                    'g1cal_rollout_core_s': (round(g1c['rollout_core_s'] / g1c['rollouts_spent'], 4) if g1c else None)},
            'eta': eta,
            'compute_used_core_h': {'part_0e': feas0['compute_used_part_0e_core_h'], 'g4_pilot_two_settings': round(pilot_core_h, 2),
                                    'g4_table_run': round(g4_core_h, 2), 'g1cal_proper_try': round(g1c_core_h, 2)}}
    (HERE / 'FEASIBILITY.json').write_text(dumps(feas))

    def short(entry):
        return {'body': entry['body'], 'walks_passing': entry['walks_passing'],
                'walks': [f"{w['reference']}: " + ('pass' if not w['failed'] else ','.join(w['failed'])) +
                          (f" (fell at {w['fell_at_s']} s)" if w['fell_at_s'] is not None else '') for w in entry['walks']]}

    passing_walks = [{'body': r['body_id'], 'w': w['w'], 'reference': f"{w['reference']['subject_code']}_{w['reference']['author_trial_index']}",
                      'in_corpus_rule': bool(r['body_pass'])} for r in recs for w in r['walks'] if w['gate_pass']]
    register = {'schema': 'physics-source-body-pass-register-v1', 'recorded_utc': recorded,
                'gate_thresholds_file': 'GATE-THRESHOLDS-P12.json', 'gate_thresholds_sha256': gate_sha,
                'rule': 'a body passes if at least 2 of its walks pass the per-walk gate; only passing walks enter the corpus',
                'counted_separately': {'bodies': 'distinct table bodies', 'walks': '12 s walks, 3 per G4 body', 'people': 'the reference walks come from 18 training people'},
                'generators': {
                    'G4': {'bodies': 'B0000-B0599', 'run': res['bodies_run'], 'setting': res['setting'][0], 'walks': res['walks'],
                           'walks_passing': n_walk_pass, 'bodies_passing': n_pass, 'passing': res['passing'],
                           'passing_walks': passing_walks, 'bodies_by_passing_walks': res['bodies_by_passing_walks'],
                           'coverage_share_of_range': {k: round(v['share_of_range'], 4) for k, v in cov.items()},
                           'rules': res['rules'], 'pass': g4_pass,
                           'failure_register_note': 'one line per body that did not pass: per walk the reference walk and the failed criteria',
                           'failure_register': [short(e) for e in res['failure_register']],
                           'source': 'G4-GENERATION-RESULT.json', 'source_sha256': sha(HERE / 'G4-GENERATION-RESULT.json')},
                    'G1': {**reg0['generators']['G1'], 'gate_note': 'judged in part 0e; every walk fails the no-fall criterion'},
                    'G1-cal': {'bodies': 'B0000-B0127', 'run': 0, 'passing': [],
                               'failure_register': ([{'body': 'NOMINAL (unit factors)',
                                                      'reason': f"no 12 s walk: best rollout {g1c['best_rollout'].get('t_s')} s, longest of any rollout {g1c_max_t} s in {g1c['rollouts_spent']} rollouts",
                                                      'per_walk_gate_failed': g1c['per_walk_gate'].get('failed')}] if g1c else []),
                               'note': 'the one proper try (lead decision 2); table bodies start only after the nominal body passes',
                               'source': 'G1CAL-PROPER-TRY.json'},
                    'G1-cal early run (part 0e; reported, not counted)': reg0['generators']['G1-cal'],
                    'G3c': {'bodies': 'B0000-B0031', 'run': 0, 'passing': [], 'failure_register': [], 'note': 'not run: G4 did not pass'},
                    'G1-planar-fallback (not a protocol generator)': reg0['generators']['G1-planar-fallback (not a protocol generator)']},
                'development_walks_in_no_count': {'G4 pilot': 'bodies B0600-B0663 with settings B52 and B53 (G4-PILOT.json)',
                                                  'G4 runner check': 'body B1023 with setting B52'}}
    (HERE / 'BODY-PASS-REGISTER.json').write_text(dumps(register))

    passed = {'schema': 'physics-source-generators-passed-v1', 'recorded_utc': recorded, 'gate_thresholds_file': 'GATE-THRESHOLDS-P12.json',
              'gate_thresholds_sha256': gate_sha, 'generators_passed': [],
              'go_no_go': decision['go_no_go'], 'clean_generators_judged_failed': ['G4', 'G1', 'G1-cal'],
              'not_judged': ['G3c', 'G3f', 'G2', 'SLIP'], 'test_group': 'sealed'}
    (HERE / 'GENERATORS-PASSED.json').write_text(json.dumps(passed, indent=1) + '\n')

    code = ['g4_generate.py', 'g4_generate_lanes.py', 'g4_register.py', 'g1cal2_search.py', 'make_part0f_record.py', 'slots_hold.py']
    outputs = ['G4-GENERATION-PLAN.json', 'G4-SETTING-B52.json', 'G4-SETTING-B53.json', 'G4-PILOT.json', 'G4-GENERATION-RESULT.json',
               'G1CAL-PROPER-TRY-PLAN.json', 'G1CAL-PROPER-TRY.json', 'FEASIBILITY.json', 'BODY-PASS-REGISTER.json', 'GENERATORS-PASSED.json',
               'logs/g4gen/pilot/PILOT-REGISTER-B52.json', 'logs/g4gen/pilot/PILOT-REGISTER-B53.json', 'logs/g4gen/run/BODIES.sha256',
               'logs/g1cal2/nominal/SUMMARY.json', 'logs/g1cal2/nominal/gens.jsonl', 'logs/g1cal2/nominal/BEST.json']
    record = {
        'schema': 'physics-source-s0-part0f-record', 'recorded_utc': recorded,
        'protocol': f'physics-source v1, PROTOCOL.json sha256 {proto_sha}',
        'scope': ('S0 part 0f: the G4 table-body run with the plan, the pilot and the frozen setting recorded first; every walk judged against '
                  'the frozen plates 1-2 gate; the body pass register; the 128-body, coverage and corpus rules; the one proper G1-cal try '
                  'with its corrected objective recorded first; the go/no-go and FEASIBILITY.json.'),
        'order_of_records': ['G4-GENERATION-PLAN.json (before any table-body walk and before the pilot)',
                             'G4-PILOT.json (development bodies B0600-B0663; setting chosen by the rule of the plan and frozen)',
                             ('G1CAL-PROPER-TRY-PLAN.json (corrected objective, before any rollout of the try; written while the G4 run was '
                              f'going: {early} of 600 table bodies had finished, {early_pass} of them passing; the pilot result was known)'),
                             'G4 run on B0000-B0599, then G4-GENERATION-RESULT.json',
                             'G1-cal proper try, then G1CAL-PROPER-TRY.json',
                             'FEASIBILITY.json, BODY-PASS-REGISTER.json, GENERATORS-PASSED.json'],
        'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0, 'test_group_bound': False,
        'measured_bytes_read_in_this_part': ('none directly. The G4 walks track the 54 reference gait cycles built in the earlier part from the '
                                             'walks of the 18 known training people (private, derived); the gate file holds thresholds from the same people.'),
        'downloads_in_this_part': 'none', 'weights_trained_in_this_part': 'none',
        'decision': decision,
        'g4': {k: g4[k] for k in ('run', 'walks_lasting_12_s', 'walks_passing', 'bodies_by_passing_walks', 'bodies_passing', 'rules',
                                  'coverage_share_of_range')},
        'g1cal': per_generator['G1-cal'],
        'procedural_notes': [
            'CPU use went through the shared slot folder: the pilot, the table run and the G1-cal search each held slots 16-23 with slots_hold.py (8 single-thread processes); CPUs 24-31 were left to the other track',
            'short single-thread steps ran on CPUs 0-15, outside the slot folder: the registers of the pilot and of the table run, the judge of the G1-cal best rollout (one recorded rollout of 3.83 s), a property check of the G1-cal objective with one 0.25 s rollout of the shipped start, and this record',
            'no process of another track was stopped; no pkill or killall was used; nothing was pushed',
            'the per-body records of the table run (600 files) and the raw arrays of the passing walks stay in the records folder and the private folder; BODIES.sha256 lists their hashes',
            'this record maker reads files that are kept in the records folder and are not in the repository: the logs folder, the records of parts 0a to 0e and the part 0e versions of the three records'],
        'outputs_sha256': {f: sha(HERE / f) for f in outputs if (HERE / f).exists()},
        'outputs_missing': [f for f in outputs if not (HERE / f).exists()],
        'code_sha256': {f: sha(HERE / f) for f in code}}
    (HERE / 'S0-PART-0F-RECORD.json').write_text(dumps(record))
    print(json.dumps({'go_no_go': decision['go_no_go'], 'why': decision['why'], 'box_left_h': box_left_h,
                      'eta': {k: eta[k] for k in ('S2_corpus', 'S3_inner_folds', 'S4_final_fits')}}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

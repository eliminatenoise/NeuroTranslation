"""S0 part 0e outputs: FEASIBILITY.json, BODY-PASS-REGISTER.json, GENERATORS-PASSED.json and S0-PART-0E-RECORD.json,
assembled from the part 0e logs and the earlier part records (standard library only). No data file is read.
Usage: python3 -I make_part0e_record.py <PROTOCOL.json>"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE / 'logs'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def main(proto_p):
    proto_sha = sha(proto_p)
    gate = load(HERE / 'GATE-THRESHOLDS.json')
    applied = load(L / 'gate/GATE-APPLIED-EXISTING.json')
    trials = load(L / 'g4/G4-CONTROLLER-TRIALS.json')
    refs = load(HERE.parent / 'private/g4/refs/REFERENCES.json')
    g1cal = load(L / 'g1cal/nominal/SUMMARY.json')
    unit = load(L / 'feasibility/UNIT-COSTS.json')
    vk = load(L / 'feasibility/VARIANT-K-LAG.json')
    rec0c = load(HERE / 'S0-PART-0C-RECORD.json')
    rec0d = load(HERE / 'S0-PART-0D-RECORD.json')
    g1cal_max_t = max(json.loads(x)['gen_max_t_s'] for x in (L / 'g1cal/nominal/gens.jsonl').read_text().splitlines())

    ok_refs = [w for w in refs['walks'] if w['ok']]
    walk_falls = {d: [w['fell_at_s'] for w in r['walks'].values()] for d, r in trials['designs'].items()}
    wall_per_sim = sorted(w['wall_per_simulated_s'] for r in trials['designs'].values() for w in r['walks'].values())
    u64 = unit['forecaster']['by_width']['64']['fit_4000_updates_s']
    u24 = unit['forecaster']['by_width']['24']['fit_4000_updates_s']
    u128 = unit['forecaster']['by_width']['128']['fit_4000_updates_s']
    per_family_s3 = 100 * u64 + 20 * u24 + 20 * u128 + 20 * u64
    tree_fit = unit['trees']['regressor_fit_s'] + unit['trees']['classifier_fit_s']
    s3_neural_h = 3 * per_family_s3 / 3600
    s3_tree_h = (320 * tree_fit / 2) / 3600 * 5          # 320 fits (pairs counted once), simulated rows up to 5x the timed table
    s4_h = (375 * u64 / 3600, 375 * u128 / 3600)
    g4_walk_s = (12.0 * wall_per_sim[0] + 1.0, 12.0 * wall_per_sim[-1] + 1.0)
    g1_rollout_s = rec0c['compute']['rollout_core_s']['g1_3d_nominal_protocol_run'] / 6000.0

    sets = applied['sets']
    feas = {
        'schema': 'physics-source-feasibility-v1',
        'protocol': {'version': 1, 'PROTOCOL.json_sha256': proto_sha, 'section': '7.7 go/no-go and 12 steps'},
        'gate_thresholds_sha256': sha(HERE / 'GATE-THRESHOLDS.json'),
        'scope': 'S0: simulation and the 18 known training people only; no test-group, reserved or evaluation byte opened; the test group is not bound',
        'decision': {
            'go_no_go': 'not decided',
            'why': ('No clean generator passes the frozen gate: G1 (3D Song-Geyer reflex, CMA-ES) never walks on the nominal body '
                    '(best survival 3.1 s at the 6,000-rollout cap; 4.18 s at 16 times the cap), so no G1 body can start; G1-cal '
                    f'(G1 plus gate penalties, run once in this part) reaches at most {g1cal_max_t:.2f} s in 6,000 rollouts. G4, the '
                    'preferred generator (muscle-driven tracking of training-people walks), was built in this part up to tracking '
                    'but no tracking controller kept even the nominal body walking: five designs fell within 0.5-2.0 s on three '
                    'references. G4 has a 2-day time box in the protocol; this attempt used part of one day, so G4 is not judged and '
                    'the stop rule\'s condition (no clean generator passes after G4 and G1) is not yet met.'),
            'stop_rule_state': {'G1': 'fails', 'G1-cal': 'tried once in S0 part 0e: fails (counts as the protocol\'s one G1-cal try)',
                                'G4': 'not judged (implementation incomplete; time box not exhausted)',
                                'if_G4_fails_after_its_time_box': 'the work stops, the test group stays sealed and the negative feasibility result is published (G1-cal already tried)',
                                'if_G4_passes': 'G4 is the S* corpus generator; G1-cal result reported and unused; G3c then runs (pooled into S* if it passes its 75% rule, not counted for the 128-body rule)'},
            'generators_passed': [],
            'passing_bodies': {'G4': 0, 'G1': 0, 'G1-cal': 0},
            'test_group': 'sealed (not bound; no byte opened)'},
        'per_generator': {
            'G1': {'kind': 'simulated, generated', 'licence': 'clean', 'judged': True, 'pass': False,
                   'walks_judged': sets['G1']['walks'], 'walks_passing': 0, 'failed_criteria_counts': sets['G1']['failed_criteria_counts'],
                   'bodies_run': 'nominal only: B0000-B0127 start from the nearest solved body (protocol 7.5) and no body is solved',
                   'compute_core_h': rec0c['compute']['rollout_core_hours_total'], 'source': 'S0-PART-0C-RECORD.json; walks re-recorded and re-judged in GATE-APPLIED-EXISTING.json'},
            'G1-cal': {'kind': 'simulated, generated, calibrated', 'licence': 'clean', 'judged': True, 'pass': False,
                       'rollouts': g1cal['rollouts_spent'], 'best_J': g1cal['best_J'], 'best_rollout_survival_s': g1cal['best_rollout']['t_s'],
                       'max_survival_any_rollout_s': g1cal_max_t, 'chosen_mapping': g1cal['chosen_mapping'],
                       'compute_core_s': g1cal['rollout_core_s'],
                       'note': 'the penalty units (2 s of survival each) let short rollouts with few stances score well; survival, the binding criterion, never exceeded 3 s, below the 8 s no-fall rule, as for G1'},
            'G4': {'kind': 'simulated, reference-tracking', 'licence': 'clean', 'judged': False,
                   'built': {'references': f'{len(ok_refs)} of 54 training walks: inverse kinematics on the person\'s scaled model and one periodic gait cycle each (g4_reference.py)',
                             'reference_speed_m_s': [min(w['speed_m_s'] for w in ok_refs), max(w['speed_m_s'] for w in ok_refs)],
                             'reference_cadence_steps_min': [min(w['cadence_steps_min'] for w in ok_refs), max(w['cadence_steps_min'] for w in ok_refs)],
                             'retargeting': 'protocol time-warp and leg-length scaling; stance-foot height correction; ankle clearance fix (g4_track.BodyReference)',
                             'controllers_tried': list(trials['designs'])},
                   'measured': {'fell_at_s_by_design': walk_falls, 'standing_2s_by_design': {d: r['standing_2s'] for d, r in trials['designs'].items()},
                                'ideal_joint_torque_diagnostic': trials['ideal_joint_torque_diagnostic']['results'],
                                'swing_clearance_min_mm_after_retargeting': {k: w['retarget']['swing_clearance_min_mm'] for k, w in next(iter(trials['designs'].values()))['walks'].items()}},
                   'blocker': ('a stable muscle-driven tracking controller: inverse dynamics with model contacts assigns most of the body weight to the '
                               'residual (soft contacts); inverse dynamics with current-state contacts and joint PD with static optimisation diverge '
                               'within 1 s; forward-linearised acceleration matching holds quiet standing but not walking; even ideal joint torques with '
                               'uniform PD gains are unstable at the 10 ms control step on the light toe and subtalar joints'),
                   'next_engineering_steps': ['multi-step (receding-horizon) control on the linearised forward dynamics instead of one-step acceleration matching',
                                              'contact-consistent reference: a short trajectory optimisation per body that keeps the stance foot on the floor and the swing foot clear (the toe joint range of +-30 deg cannot reproduce pre-swing)',
                                              'implicit damping or a 1 ms inner loop for the toe and subtalar joints',
                                              'then the protocol run: B0000-B0599, 3 walks each, the frozen gate, the 128-body rule'],
                   'bodies_run': 'nominal only (development); B0000-B0599 not run'},
            'G3c': {'judged': False, 'why': 'runs only if G4 passes and is driven by the G4 tracker (protocol 7.5); assembled and licence-clean (part 0c)',
                    'S_star_rule': 'pooled into S* if it passes its own 75% rule; not counted for the 128-body rule (fixed in parts 0a-0c, before any G3c walk)'},
            'G3f': {'judged': False, 'why': 'driven by the G4 tracker; private, scores only'},
            'G2': {'judged': False, 'why': 'optional; v1 says it cannot satisfy the go/no-go; the policy is Apache-2.0 (verified), so counting it is a lead decision (version 2)'},
            'SLIP': {'judged': False, 'why': 'optional control; not run'},
            'reported_not_generators': {
                'G1_planar_fallback': {'walks': sets['G1-planar-fallback']['walks'], 'passing': 0,
                                       'failed_criteria_counts': sets['G1-planar-fallback']['failed_criteria_counts']},
                'published_policy_unscreened_control': {'walks': 1, 'passing': 0, 'failed': sets['published-policy-unscreened']['items'][0]['per_walk']['failed'],
                                                        'corpus_over_all_walks_reported_only': sets['published-policy-unscreened']['corpus_over_all_walks_reported_only']}}},
        'variant_K': {'measured': vk['rows'], 'matched_filter_share_beyond_100ms': vk['matched_filter_share_beyond_100ms'],
                      'lag_ms_at_1pct': vk['lag_ms_at_1pct_matched_filter'],
                      'finding': '100 ms leaves 3.2% of the matched zero-lag filter\'s impulse-response area after the issue time; 1% is reached at 160 ms',
                      'proposal_for_binding': vk['rule_proposed_for_binding'],
                      'limit': 'the cohort\'s own processing filter is not documented in the files read; the matched stand-in filter is measured'},
        'measured_unit_costs': {'source': 'logs/feasibility/UNIT-COSTS.json (one thread, CPU-pinned)', **{k: unit[k] for k in ('forecaster', 'trees', 'virtual_lab_and_task_code')},
                                'g1_rollout_core_s': g1_rollout_s, 'g4_controller_wall_per_simulated_s': [wall_per_sim[0], wall_per_sim[-1]],
                                'cr_emg_cpu_s_per_walk_second': rec0d['cr_emg']['timing']['cpu_s_per_walk_second_12_channels_median']},
        'eta': {
            'basis': 'measured unit costs above; 12 single-thread lanes on CPUs 16-31 through the shared slot files; core-hours are single-thread CPU time',
            'S2_corpus': {'state': 'blocked: no generator passed',
                          'G4_if_completed': {'walks': 1800, 'core_s_per_walk': list(g4_walk_s), 'core_h': [1800 * g4_walk_s[0] / 3600, 1800 * g4_walk_s[1] / 3600],
                                              'wall_h_12_lanes': [1800 * g4_walk_s[0] / 3600 / 12, 1800 * g4_walk_s[1] / 3600 / 12]},
                          'CR_EMG_on_G4': {'core_h': rec0d['cr_emg']['timing']['corpus_projection_at_this_rate']['G4']['core_hours']},
                          'virtual_lab_windows': {'core_h': 1800 * 3 * unit['virtual_lab_and_task_code']['s_per_traversal'] / 3600},
                          'G1_if_it_walked': {'rollouts': 6000 + 127 * 3 * 1200, 'core_h': (6000 + 127 * 3 * 1200) * g1_rollout_s / 3600},
                          'MyoGen': 'part 0d proposal: at most 25 core-h of MUAP sets; spike trains not timed'},
            'S3_inner_folds': {'neural_fits': 480, 'core_h_neural': s3_neural_h, 'tree_fits': 320, 'core_h_trees_upper': s3_tree_h,
                               'wall_h_12_lanes': (s3_neural_h + s3_tree_h) / 12,
                               'note': 'per family: stage A 5 recipes at width 64, stage B widths 24, 128 and 64 with the body vector; 4 folds x 5 seeds; 4,000 updates each'},
            'S4_final_fits': {'fits': 375, 'core_h_range_width_64_to_128': list(s4_h), 'wall_h_12_lanes': [s4_h[0] / 12, s4_h[1] / 12]},
            'S5_test': {'download': 'the physics-source group of the walking-scale allocation after binding (draft binding: 10 people, 30 walks, about 25 MB compressed, plus static trials); paced ranged reads, minutes',
                        'issue_and_score_core_h': 300 * 42000 / 10000 * unit['forecaster']['by_width']['64']['s_per_10000_rows_forecast'] / 3600,
                        'note': 'about 300 seed-models x 42,000 plate rows; scoring and replay take seconds; the step is bounded by the admissions and reviews, not compute'},
            'critical_path': 'G4 engineering (S0), then binding and its separate review (S1); compute for S2-S5 is about 15-30 core-hours once a generator passes'},
        'compute_used_part_0e_core_h': 0.7,
    }
    (HERE / 'FEASIBILITY.json').write_text(json.dumps(feas, indent=1) + '\n')

    register = {'schema': 'physics-source-body-pass-register-v1', 'gate_thresholds_sha256': sha(HERE / 'GATE-THRESHOLDS.json'),
                'rule': 'a body passes if at least 2 of its walks pass the per-walk gate; only passing walks enter the corpus',
                'generators': {
                    'G4': {'bodies': 'B0000-B0599', 'run': 0, 'passing': [], 'failure_register': [],
                           'note': 'not run on table bodies: the tracking controller does not walk the nominal body yet (development walks in logs/g4/G4-CONTROLLER-TRIALS.json)'},
                    'G1': {'bodies': 'B0000-B0127', 'run': 0, 'passing': [],
                           'failure_register': [{'body': 'NOMINAL (unit factors)', 'reason': 'no walk: best survival 3.1 s at the cap, 4.18 s at 16 times the cap', 'walks_judged': sets['G1']['walks']}],
                           'note': 'table bodies start from the nearest solved body; none is solved'},
                    'G1-cal': {'bodies': 'B0000-B0127', 'run': 0, 'passing': [],
                               'failure_register': [{'body': 'NOMINAL (unit factors)', 'reason': f'no walk: max survival {g1cal_max_t:.2f} s in 6,000 rollouts'}]},
                    'G1-planar-fallback (not a protocol generator)': {'bodies': ['B0098', 'B0037', 'B0034', 'B0061', 'B0081', 'B0060'], 'passing': [],
                                                                      'walks': sets['G1-planar-fallback']['walks']}}}
    (HERE / 'BODY-PASS-REGISTER.json').write_text(json.dumps(register, indent=1) + '\n')
    passed = {'schema': 'physics-source-generators-passed-v1', 'gate_thresholds_sha256': sha(HERE / 'GATE-THRESHOLDS.json'),
              'generators_passed': [], 'go_no_go': 'not decided (G4 not judged)', 'clean_generators_judged_failed': ['G1', 'G1-cal'],
              'not_judged': ['G4', 'G3c', 'G3f', 'G2', 'SLIP']}
    (HERE / 'GENERATORS-PASSED.json').write_text(json.dumps(passed, indent=1) + '\n')

    code = ['gate_thresholds.py', 'gate_apply.py', 'gate_judge.py', 'g4_extract_pig.py', 'g4_reference.py', 'g4_track.py', 'g4_trials.py',
            'g1cal_search.py', 'feasibility_timing.py', 'variant_k_lag.py', 'slot_run.sh', 'slots_hold.py', 'make_part0e_record.py']
    outputs = ['GATE-THRESHOLDS.json', 'FEASIBILITY.json', 'BODY-PASS-REGISTER.json', 'GENERATORS-PASSED.json',
               'logs/gate/GATE-APPLIED-EXISTING.json', 'logs/gate/GATE-FROZEN-AT.txt', 'logs/g4/PIG-EXTRACT.json', 'logs/g4/G4-CONTROLLER-TRIALS.json',
               'logs/g1cal/nominal/SUMMARY.json', 'logs/g1cal/nominal/gens.jsonl', 'logs/g1cal/nominal/BEST.json',
               'logs/feasibility/UNIT-COSTS.json', 'logs/feasibility/VARIANT-K-LAG.json',
               'logs/gate/GATE-THRESHOLDS.draft.json', 'logs/gate/GATE-THRESHOLDS.draft2.json', 'logs/gate/GATE-THRESHOLDS.draft3.json',
               'logs/gate/GATE-THRESHOLDS.draft4.json']
    private = ['../private/g4/PIG-54.npz', '../private/g4/refs/REFERENCES.json']
    record = {
        'schema': 'physics-source-s0-part0e-record',
        'protocol': f'physics-source v1, commit 77b9961, PROTOCOL.json sha256 {proto_sha}',
        'scope': ('S0 part 0e: the realism gate frozen from the 18 training people (GATE-THRESHOLDS.json), the gate applied to every '
                  'simulated walk that exists, the per-generator go/no-go, G1-cal once, a G4 build attempt (no earlier part built G4), '
                  'FEASIBILITY.json with measured unit costs and ETAs for S2-S5, and the variant-K lag measurement.'),
        'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0, 'test_group_bound': False,
        'measured_bytes_read_in_this_part': {'what': 'the 54 local walk files of the 18 training people (plate forces, Plug-in Gait outputs and markers) and their 18 static trials (pelvis angles), each checked against its PROTOCOL.json or BODY-DESCRIPTORS-18.json sha256 first', 'people': 18, 'walks': 54, 'static_trials': 18},
        'downloads_in_this_part': 'none',
        'corrections_of_admitted_protocol_touching_S0': rec0d['corrections_of_admitted_protocol_touching_S0'] + [
            {'item': 'G1 go/no-go decided in S0 (carried)', 'status_in_part_0e': 'G1 fails the frozen gate (all 9 judged walks fail; no body solved). G1-cal tried once here: fails.'},
            {'item': 'review minor: G4 vertical residual', 'status_in_part_0e': 'the G4 tracker caps the vertical residual at 5% of body weight (horizontal 6% each, so the force stays within the protocol 10%) and per-walk records report the residual vertical share of support (gate_apply.per_walk)'},
            {'item': 'review minor: variant K rule', 'status_in_part_0e': '100 ms leaves 3.2% of the matched filter after the issue time; a 1% rule gives 160 ms (FEASIBILITY.json variant_K); the lead fixes the rule at binding'},
            {'item': 'review minor: held-fold people in gate thresholds', 'status_in_part_0e': 'GATE-THRESHOLDS.json uses all 18 as protocol 7.7 writes; G1-cal targets come from it; the sentence the review asks for belongs to the protocol text (lead)'}],
        'gate': {'file': 'GATE-THRESHOLDS.json', 'sha256': sha(HERE / 'GATE-THRESHOLDS.json'), 'frozen_at_utc': (L / 'gate/GATE-FROZEN-AT.txt').read_text().strip(),
                 'stance_time_s': gate['per_walk']['stance_time_s'], 'joint_box': {k: [v['low'], v['high']] for k, v in gate['per_generator']['joint_box']['features'].items()},
                 'measured_share_inside_box_people_equal': gate['per_generator']['joint_box']['measured_share_inside_jointly_people_equal'],
                 'onset_rate_per_traversal': {k: [v['low'], v['high']] for k, v in gate['per_generator']['onset_rate_per_traversal']['plates'].items()},
                 'drafts_before_freezing': ['draft: all plate runs, 0.9/1.1 widening (impulse lower bound narrowed because P5 < 0)',
                                            'draft2: one-foot runs by markers with a 50 mm margin (swing foot over the plate counted)',
                                            'draft3: grounded markers, 50 mm margin (adjacent plates miscounted; plate-4 offset merged a whole walk)',
                                            'draft4 = frozen: grounded markers, no margin, force minus the walk-plate unloaded offset'],
                 'note': 'all drafts were computed from training people only and before any G4 walk existed; G1 and planar walks had already failed fixed criteria in part 0c'},
        'gate_applied': {k: {'walks': v['walks'], 'passing': v['walks_passing']} for k, v in sets.items()},
        'g4_attempt': feas['per_generator']['G4'],
        'g1cal': feas['per_generator']['G1-cal'],
        'decision': feas['decision'],
        'procedural_notes': ['pkill was used once by mistake while stopping my own reference build; its pattern matched only processes of this part (the build and the shell that ran pkill); no other process was affected. Later stops used kill on recorded PIDs.',
                             'CPU use went through the shared slot files (/tmp slot folder, walking-scale lanes.py convention): single jobs with slot_run.sh on free slots 16-19, the G1-cal pool with slots_hold.py on 12 slots (19-23, 25-31) while another track held slot 24'],
        'outputs_sha256': {f: sha(HERE / f) for f in outputs if (HERE / f).exists()},
        'private_sha256': {f: sha(HERE / f) for f in private if (HERE / f).exists()},
        'code_sha256': {f: sha(HERE / f) for f in code},
    }
    (HERE / 'S0-PART-0E-RECORD.json').write_text(json.dumps(record, indent=1) + '\n')
    print(json.dumps({'decision': feas['decision']['go_no_go'], 'eta': feas['eta']['S3_inner_folds'], 's4': feas['eta']['S4_final_fits'],
                      'g4_if': feas['eta']['S2_corpus']['G4_if_completed']}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])

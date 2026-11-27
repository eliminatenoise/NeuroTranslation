"""Write S0-PART-0C-RECORD.json from the part 0c outputs (controllers: G1 and its planar fallback, G2, G3c/G3f assembly).
Python standard library only.
Usage: python -I make_part0c_record.py <s0 dir>"""
import hashlib
import json
import statistics
import sys
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text())


def main():
    s0 = Path(sys.argv[1])
    L = s0 / 'logs' / 'g1'
    p0a = load(s0 / 'S0-PART-0A-RECORD.json')
    n3 = load(L / 'nominal' / 'SUMMARY.json')
    npl = load(L / 'nominal-planar' / 'SUMMARY.json')
    dg = load(L / 'diag-beyond-cap' / 'SUMMARY.json')
    ex = load(L / 'planar-extremes' / 'SUMMARY.json')
    ck = load(L / 'G1-CHECKS.json')
    dl = load(L / 'REFLEX-SOURCE-DOWNLOADS.json')
    g3 = load(s0 / 'logs' / 'g3' / 'G3-ASSEMBLY.json')
    first_log = (L / 'nominal.first-run-summary-failed' / 'gens.jsonl').read_bytes()
    replay_log = (L / 'nominal' / 'gens.jsonl').read_bytes()
    gens3 = [json.loads(x) for x in replay_log.decode().splitlines()]
    pw = ck['best_walk_gate_numbers']['planar']

    ext = {}
    for b in ex['bodies']:
        r = ex['result'][b]
        ext[b] = {'body_passes': ex['body_passes'][b], 'speeds': {}}
        for ph in ('low', 'mid', 'high'):
            w = r[ph]['walk']
            ext[b]['speeds'][ph] = {
                'target_speed_m_s': r[ph]['target_speed_m_s'], 'rollouts': r[ph]['rollouts'], 'best_J': r[ph]['best_J'],
                'survived_12_s': r[ph]['solved'], 'walk_fell_at_s': w['fell_at_s'], 'walk_pass': w['pass'],
                'criteria': w.get('criteria'), 'stance_peak_bw': w.get('stance_peak_bw'),
                'double_support_median': w.get('double_support_median'), 'flight_fraction': w.get('flight_fraction'),
                'cadence_steps_min': w.get('cadence_steps_min'), 'speed_m_s': w.get('speed_m_s'),
                'planar_joint_force_rms_bw_lateral': (w.get('unexplained_force_rms_bw') or {}).get('lateral'),
                'planar_joint_moment_rms_n_m_roll': (w.get('unexplained_moment_rms_n_m') or {}).get('roll'),
                'raw_sha256': w['raw_sha256']}
    n_walks = 3 * len(ex['bodies'])
    n_survive = sum(1 for b in ext.values() for s in b['speeds'].values() if s['walk_fell_at_s'] is None)
    n_walk_pass = sum(1 for b in ext.values() for s in b['speeds'].values() if s['walk_pass'])
    survivors = [s for b in ext.values() for s in b['speeds'].values() if s['walk_fell_at_s'] is None and s['stance_peak_bw']]

    core = {'g1_3d_nominal_protocol_run': n3['rollout_core_s'], 'g1_3d_nominal_identical_replay': n3['rollout_core_s'],
            'g1_beyond_cap_diagnostics': dg['rollout_core_s'], 'g1_planar_nominal': npl['rollout_core_s'],
            'g1_planar_extremes': ex['rollout_core_s']}
    rec = {
        'schema': 'physics-source-s0-part0c-record',
        'protocol': p0a['protocol'],
        'scope': 'S0 part 0c, the controllers: G1 (Song-Geyer reflex controller with CMA-ES, PROTOCOL.md 7.5) on the nominal '
                 'body within the protocol cap; diagnostic G1 searches beyond the cap; the planar fallback named in the S0 task '
                 '(pelvis roll, yaw and lateral translation held; not a generator of the admitted protocol) on the nominal body '
                 'and six extreme G1 bodies; G2; the G3c and G3f assembly. Simulation only.',
        'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0, 'test_group_bound': False,
        'measured_bytes_read_in_this_part': 0,
        'downloads_in_this_part': {'what': dl['source'] + ' (controller core, shipped gains, tutorial interface, notebook)',
                                   'licence': dl['licence'], 'files': dl['files'], 'total_bytes': dl['total_bytes']},
        'corrections_of_admitted_protocol_touching_S0': [
            dict(p0a['corrections_of_admitted_protocol_touching_S0'][0],
                 status_in_part_0c='carried unchanged; the policy and its walks are licence-clean in every S0 record. '
                                   'G2 is not part of S0 (see g2).'),
            dict(p0a['corrections_of_admitted_protocol_touching_S0'][1],
                 status_in_part_0c='decided here: G1 does not pass (g1_decision). Spent on G1 in S0: about '
                                   f"{sum(core.values()) / 3600:.1f} core-hours of rollouts, well under the 40 core-hour allowance; "
                                   'more search would not change the decision (g1_beyond_cap_diagnostics).'),
            dict(p0a['corrections_of_admitted_protocol_touching_S0'][2],
                 status_in_part_0c='carried unchanged and now checked on the assembled model: every element of the MoBL-ARMS '
                                   'arm and hand chain is removed (g3.G3c.removed_counts), so G3c is licence-clean. G3c runs only '
                                   'if G4 passes, driven by the G4 tracker (PROTOCOL.md 7.5); if it then passes its 75% rule its '
                                   'passing walks are pooled into S*, tagged simulated, reference-tracking, and it does not count '
                                   'toward the 128-body go/no-go. Fixed before any G3c walk exists, so before S3; for BINDING '
                                   'item 6.')],
        'g1_implementation': {
            'controller': 'MyoSuite tutorial reflex_ctr.py (Song and Geyer 2015, 3D, 46 parameters, 10 ms control step), imported '
                          'unchanged by sha256 from the pinned commit; its 46 parameters are searched',
            'interface': 'own (g1_reflex.py) so that any compiled body of the scaling engine can be driven; same muscle groups as the '
                         'tutorial (70 muscles; edl, ehl, fdl, fhl and tfl get zero excitation as in the tutorial); same physics '
                         'step as myoLegWalk-v0 (excitations clipped to [0, 1], 10 x 1 ms steps, then mj_forward)',
            'defects_of_the_published_tutorial_interface_in_myo_sim_0_2_5': {
                'initial_state': ck['tutorial_initial_state'],
                'initial_state_reading': 'with the tutorial\'s own reset (keyframe 2, six joint angles overwritten, root at 0.92 m) the '
                                         'right foot, which the controller treats as swinging, is about 55 mm inside the floor and '
                                         'carries 1.76 body weights, and the left foot, which the controller treats as in stance, '
                                         'is 38 mm above the floor. Lifting that pose to 2 mm clearance leaves both legs in swing '
                                         'after the first update: ' + json.dumps(ck['tutorial_pose_2mm_clearance_first_update_phases']),
                'rate_signals': {'correlation_with_finite_difference': ck['rate_signal_vs_finite_difference_correlation'],
                                 'samples': ck['rate_signal_samples'],
                                 'reading': 'the published dalpha and dphi_knee have the opposite sign of the time derivative of the '
                                            'controller\'s own alpha and phi_knee'}},
            'initial_state_used': 'keyframe 2 of myoLegWalk-v0 unchanged (right leg in mid-swing, left leg in stance, as the '
                                  'controller assumes), root forward speed = target speed, root height with the lowest left-foot point '
                                  'on the floor; if the left foot then carries 0.1 body weight or less, the root is lowered in 0.5 mm '
                                  'steps until it carries more (nominal: no lowering, 0.157 body weight; B0081: 20.5 mm)',
            'sensor_mappings_tried': {'published': 'tutorial signals', 'consistent': 'rates with the sign of the angle derivatives',
                                      'consistent_flip_alpha_f': 'as consistent, frontal leg angle sign flipped'},
            'mapping_rule': 'fixed before the run: each mapping 20 CMA-ES generations from the shipped gains, same seed; the highest '
                            'best objective continues, ties within 0.01 to consistent; all rollouts count against the 6,000 cap',
            'objective': {'formula': 'J = t_s - integral (0.4 min(|v_1s - v*| / v*, 1) + 0.4 min(mean_m a_m^3 / 0.05, 1)) dt, '
                                     'one rollout of at most 12 s', 'measured_data_term': False,
                          'fall': 'pelvis below 0.6 x standing pelvis height or any non-foot floor contact (the gate rule)',
                          'note': 'the effort term saturates at mean a^3 = 0.05, so above that level it no longer separates gait '
                                  'candidates; survival dominates by construction (each second adds at least 0.2)'},
            'cma_es': 'own implementation (cmaes.py, Hansen tutorial defaults), population 24, initial standard deviations '
                      '0.2 max(|p|, 0.5), step size 1, restart from the best with step size 0.5 after 40 generations without a '
                      'gain above 0.01',
            'shipped_gains_rollouts': ck['shipped_parameters_rollouts']},
        'g1_protocol_run_nominal_3d': {
            'body': 'nominal (unit factors; 75.22 kg, 1.70 m)', 'target_speed_m_s': n3['target_speed_m_s'],
            'rollouts': n3['rollouts_spent'], 'cap': n3['cap'], 'pilot_best_J': n3['pilot_best_J'],
            'chosen_mapping': n3['chosen_mapping'], 'restarts': n3['restarts'], 'best_J': n3['best_J'],
            'best_rollout': n3['best_rollout'],
            'best_walk_gate_numbers': ck['best_walk_gate_numbers']['3d'],
            'fall_mode_of_best': 'no gait: within 3.1 s the pelvis yaws by up to 150 degrees, hip adduction reaches its 30 degree '
                                 'limit on both sides, pelvis forward velocity swings between about -5 and +4.5 m/s, and the walker '
                                 'falls sideways (roll above 100 degrees at the fall)',
            'max_survival_any_rollout_s': max(g['gen_max_t_s'] for g in gens3),
            'replay': {'first_run_summary_write_failed': 'a NumPy bool was not JSON-serialisable; the 6,000 rollouts had run',
                       'replay_generation_log_byte_identical': first_log == replay_log,
                       'generation_log_sha256': hashlib.sha256(replay_log).hexdigest(),
                       'best_J_recomputed_with_final_code': ck['reproduction']['3d']},
            'solved': False, 'rollout_core_s': n3['rollout_core_s'], 'wall_s': n3['wall_s']},
        'g1_beyond_cap_diagnostics': {
            'status': 'diagnostic only, beyond the protocol cap; cannot count as G1',
            'runs': {k: {'mapping': v['mapping'], 'rollouts': v['spent'], 'restarts': v['restarts'], 'best_J': v['best_J'],
                         'best_survival_s': v['best_rollout']['t_s']} for k, v in dg['runs'].items()},
            'starts': 'D1 shipped gains (4 seeds), D2 the planar fallback\'s best gains (2 seeds), D3 the protocol run\'s best gains (2 seeds)',
            'total_rollouts': sum(v['spent'] for v in dg['runs'].values()),
            'best_survival_s': max(v['best_rollout']['t_s'] for v in dg['runs'].values()),
            'rollout_core_s': dg['rollout_core_s'], 'wall_s': dg['wall_s'],
            'reading': '16 times the nominal cap, from three kinds of start, gives no 3D walk longer than about 4 s'},
        'g1_planar_fallback': {
            'status': 'named in the S0 task as the G1 fallback; not a generator of the admitted protocol (PROTOCOL.md 7.5 lists '
                      'none), so its walks could enter only through a version 2',
            'implementation': 'root free joint replaced by a forward slide, a vertical slide and a pitch hinge (g1_reflex.planarise); '
                              f"initial state equal to the free body's to {ck['planar_vs_free_initial_state']['largest_body_position_difference_m']:.1e} m",
            'nominal': {'rollouts': npl['rollouts_spent'], 'pilot_best_J': npl['pilot_best_J'], 'chosen_mapping': npl['chosen_mapping'],
                        'best_J': npl['best_J'], 'best_rollout': npl['best_rollout'], 'walk_gate_numbers': pw,
                        'rollout_core_s': npl['rollout_core_s']},
            'support_wrench': {'planar_nominal_walk': {'lateral_force_rms_bw': pw['unexplained_force_rms_bw']['lateral'],
                                                       'roll_moment_rms_n_m': pw['unexplained_moment_rms_n_m']['roll'],
                                                       'yaw_moment_rms_n_m': pw['unexplained_moment_rms_n_m']['yaw']},
                               'free_3d_walk_numerical_floor': ck['unexplained_wrench_best_walks']['3d'],
                               'reading': 'the planar joints supply a lateral force of about a third of body weight (RMS) and a roll '
                                          'moment of about 80 N m (RMS). PROTOCOL.md 7.2 allows no external force other than a logged '
                                          'tracking residual, and the residual cap is 5% of body weight (7.7)'},
            'extreme_bodies': {'bodies': {'B0098': 'shortest', 'B0037': 'tallest', 'B0034': 'lightest', 'B0061': 'heaviest',
                                          'B0081': 'weakest relative to mass', 'B0060': 'strongest relative to mass'},
                               'warm_start': 'planar nominal best', 'split': ex['split'], 'result': ext,
                               'walks': n_walks, 'walks_surviving_12_s': n_survive, 'walks_passing': n_walk_pass,
                               'surviving_walks_stance_peak_median_bw': sorted(s['stance_peak_bw']['median'] for s in survivors),
                               'rollout_core_s': ex['rollout_core_s']}},
        'g1_bodies_B0000_B0127': 'not run: PROTOCOL.md 7.5 starts every other body from the nearest solved body, and no 3D body is '
                                 'solved (the nominal never survives more than about 4 s, even at 16 times its cap)',
        'g1_decision': {
            'G1': 'does not pass. The protocol G1 (3D) does not walk on the nominal body within its 6,000-rollout cap (best survival '
                  f"{n3['best_rollout']['t_s']} s), so no body can start from a solved body and the 128-body rule cannot be met. "
                  'Searching 16 times longer from three kinds of start gives at most about 4 s, so the result does not depend on the '
                  'cap.',
            'G1_planar_fallback': 'does not pass either: its walks need the planar joints to hold up to a third of body weight '
                                  'sideways and about 80 N m of roll moment (RMS), which the protocol\'s external-force check '
                                  'excludes, and they fail the fixed per-walk criteria (stance peak force, double support, flight; '
                                  'extreme_bodies). It is also not a protocol generator.',
            'consequence': 'the go/no-go now rests on G4 (another S0 part). If G4 fails, the protocol tries G1-cal once (G1 with the '
                           'gate targets as penalties); G1-cal uses this same controller, which cannot keep the 3D model up for more '
                           'than about 4 s, so it is expected to fail for the same reason (an inference, not run here). If both '
                           'fail, the work stops, the test group stays sealed and the negative feasibility result is published.',
            'gate_thresholds': 'GATE-THRESHOLDS.json is not frozen yet, so the stance-time criterion was not applied. It cannot '
                               'change the decision: every walk already fails at least one fixed criterion or falls.'},
        'g2': 'not run in S0: PROTOCOL.md section 12 lists the S0 work without G2, and 7.5 makes G2 optional ("only if time '
              'remains") and unable to satisfy the go/no-go. With the policy licence verified as Apache-2.0, whether G2 may count '
              'is the lead\'s decision through a version 2.',
        'g3': {'G3f': g3['G3f'],
               'G3c': {k: v for k, v in g3['G3c'].items() if k != 'removed'},
               'G3c_removed_elements_listed_in': 'logs/g3/G3-ASSEMBLY.json',
               'driven_by': 'the G4 tracker (PROTOCOL.md 7.5: "not by transplanted reflex gains, because MuscleMimic changed muscle '
                            'paths and attachments"). The S0 task text asked for G1 leg gains; that is not done, because the '
                            'protocol says otherwise and because G1 has no walking gains to transplant.',
               'not_done': 'body scaling for G3c and G3f (needs a segment map for the full-body chain and a port of the engine to '
                           'MuJoCo 4.0.1) and any driven G3c walk: both wait for G4'},
        'compute': {'rollout_core_s': core, 'rollout_core_hours_total': sum(core.values()) / 3600,
                    'note': 'rollout core-seconds summed in the workers; recorded walks, checks and the assembly add a few core-minutes; '
                            'at most 16 single-thread processes on CPUs 16-31'},
        'open_items_for_the_lead': [
            'G1 decision: G1 does not pass (g1_decision); the go/no-go now depends on G4, then G1-cal once.',
            'The planar fallback is not a protocol generator and fails the external-force check; no version 2 is proposed for it.',
            'The published tutorial interface has two defects in myo_sim 0.2.5 (initial state, rate-signal sign). The G1 code here '
            'records both and tries both mappings; neither makes the 3D model walk.',
            'G1-cal, if G4 fails: same controller; expected to fail for the same reason (inference).',
            'G3c driven walks and G3c/G3f body scaling wait for G4 (driver) and a full-body segment map.',
            'G2 stays outside S0 unless a version 2 brings it in.'],
    }
    outputs = ['logs/g1/nominal/SUMMARY.json', 'logs/g1/nominal/gens.jsonl', 'logs/g1/nominal/BEST.json',
               'logs/g1/nominal.first-run-summary-failed/gens.jsonl', 'logs/g1/nominal.first-run.log', 'logs/g1/nominal.log',
               'logs/g1/nominal-planar/SUMMARY.json', 'logs/g1/nominal-planar/gens.jsonl', 'logs/g1/nominal-planar/BEST.json',
               'logs/g1/diag-beyond-cap/SUMMARY.json', 'logs/g1/diag-beyond-cap/gens.jsonl',
               'logs/g1/planar-extremes/SUMMARY.json', 'logs/g1/planar-extremes/gens.jsonl',
               'logs/g1/planar-extremes.failed-start-rule.log', 'logs/g1/G1-CHECKS.json', 'logs/g1/REFLEX-SOURCE-DOWNLOADS.json',
               'logs/g3/G3-ASSEMBLY.json',
               'g1_reflex.py', 'cmaes.py', 'g1_search.py', 'g1_diag.py', 'g1_bodies.py', 'g1_walk.py', 'g1_checks.py',
               'g3_assemble.py', 'fetch_reflex_source.py', 'make_part0c_record.py']
    rec['outputs_sha256'] = {o: sha(s0 / o) for o in outputs if (s0 / o).exists()}
    rec['outputs_missing'] = [o for o in outputs if not (s0 / o).exists()]
    out = s0 / 'S0-PART-0C-RECORD.json'
    out.write_text(json.dumps(rec, indent=1) + '\n')
    print(out, sha(out))


if __name__ == '__main__':
    main()

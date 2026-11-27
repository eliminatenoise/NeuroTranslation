"""Write S0-PART-0B-RECORD.json from the part 0b check outputs (body-scaling engine). Python standard library only.
Usage: python -I make_part0b_record.py <s0 dir> <PART-0A record json>"""
import hashlib
import json
import sys
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    s0 = Path(sys.argv[1])
    part0a = json.loads(Path(sys.argv[2]).read_text())
    chk = json.loads((s0 / 'logs' / 'PART-0B-CHECK.json').read_text())
    first = json.loads((s0 / 'logs' / 'PART-0B-CHECK.first-run.json').read_text())
    bt = chk['body_table_build']
    u = chk['unit_factor_build']
    rec = {
        'schema': 'physics-source-s0-part0b-record',
        'protocol': part0a['protocol'],
        'scope': 'S0 part 0b: the MjSpec body-scaling engine (PROTOCOL.md 7.3) in environment B, its checks, and a build of all '
                 '1,024 bodies of the ALLOCATION.json table. Simulation only; no measured byte was read or downloaded in this part.',
        'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0, 'test_group_bound': False, 'downloads_in_this_part': 0,
        'corrections_carried_from_part0a': [c['item'] for c in part0a['corrections_of_admitted_protocol_touching_S0']],
        'protocol_checks_7_3': {
            'nominal_build_reproduces_compiled_model': {
                'mjb_sha256_this_install': {'unmodified': u['unmodified_mjb_sha256_this_install'], 'unit_build': u['unit_build_mjb_sha256_this_install'],
                                            'walking_env_model': u['walking_env_model_mjb_sha256_this_install'],
                                            'unit_build_with_env_edits': u['unit_build_with_env_edits_mjb_sha256']},
                'fingerprint': {'unmodified': u['unmodified_fingerprint'], 'unit_build': u['unit_build_fingerprint'],
                                'walking_env_model_and_part0a_policy_walk': u['walking_env_model_fingerprint'],
                                'unit_build_with_env_edits': u['unit_build_with_env_edits_fingerprint']},
                'pass': u['reproduces_mjb'] and u['reproduces_fingerprint'], 'deterministic_repeat_builds': u['deterministic']},
            'leg_length_and_mass_sums_match_body_table': {
                'bodies': bt['records'], 'max_rel_err_total_mass': bt['max_rel_err']['mass_rel_err'],
                'max_rel_err_per_body_mass_vs_k_mass_x_nominal': bt['max_rel_err']['per_body_mass_max_rel_err'],
                'max_rel_err_hip_to_ankle_vs_segment_scale_x_nominal': bt['max_rel_err']['leg_length_rel_err'],
                'max_rel_err_thigh_plus_shank_vs_segment_scale_x_nominal': bt['max_rel_err']['segment_sum_rel_err'],
                'pass': bt['checks_pass'] == bt['expected'] and not bt['errors']},
        },
        'engine_rules_and_decisions_for_the_lead': [
            {'item': 'unmodified model', 'rule': u['unmodified_model'] + '. With the environment\'s own post-compile edit '
             '(terrain height field hidden) the unit build equals the myoLegWalk-v0 model of the part 0a policy walk.'},
            {'item': 'thigh/shank split', 'protocol_md': 'ratio +-6% at constant leg length', 'protocol_json': 'thigh x sqrt(f), shank / sqrt(f)',
             'engine': chk['thigh_shank_rule']['engine'],
             'difference': f"thigh and shank factors differ from the sqrt(f) form by at most {chk['thigh_shank_rule']['max_abs_rel_diff_thigh_factor']:.2e} "
                           f"relative; the sqrt(f) form would change leg length by {chk['thigh_shank_rule']['leg_length_change_under_sqrt_rule_range'][0]:+.2e} "
                           f"to {chk['thigh_shank_rule']['leg_length_change_under_sqrt_rule_range'][1]:+.2e} and fail the leg-length check.",
             'decision': 'exact constant-leg-length split (satisfies the ratio of both texts and the md constraint); lead to confirm or amend in BINDING or v2'},
            {'item': 'muscle length ranges "recomputed at compile time"',
             'engine': 'shipped range x median over a 16,384-configuration joint grid of (scaled / nominal muscle-tendon length), one factor per '
                       'muscle (OpenSim scaling convention); tendon spring length likewise',
             'why_not_mujoco_lengthrange': chk['mujoco_lengthrange_default_attempt'],
             'why_not_mujoco_lengthrange_other_options': 'logs/LR-OPTION-PROBES.txt: 7 of 8 option sets fail to converge; the one that converges '
                                                          '(inttotal 30, interval 6, accel 40) differs from the shipped ranges by up to -46% (30 muscles beyond 2%)',
             'why_not_grid_extremes': 'grid extremes are set by wrapping artefacts for some muscles (glmax3 nominal grid minimum 0.161 m against the shipped '
                                      'range start 0.298 m; B0000 glmax3 extreme ratio 1.41 while its median ratio is about 1.0)',
             'decision': 'median-ratio rule; exact identity at unit factors; exactly s under uniform scaling (tests below); lead to confirm'},
            {'item': 'vmax unit', 'protocol': '8 to 12 optimal fibre lengths per second', 'engine': 'MuJoCo muscle parameter vmax (units of the muscle\'s '
             'L0 per second), nominal 10 in every MyoLeg muscle; the table value is written to gain and bias parameter 6',
             'note': 'MuJoCo L0 is the length-range span divided by the operating range, not an OpenSim optimal fibre length; the nominal 10 matches '
                     'the usual OpenSim default of 10 optimal fibre lengths per second, so the table range is +-20% around nominal'},
            {'item': 'contact', 'engine': 'floor and every foot contact geometry carry the table friction and solref time constant; MuJoCo uses exactly '
             'these in foot-floor contacts (checked in live contacts of every body)'},
            {'item': 'kept unchanged', 'engine': 'hinge axes and all orientations (OpenSim convention); joint damping and armature; activation dynamics; '
             'mass distribution fractions (one mass factor for all bodies); world contents (floor geometry, scene, the pelvis_target site); the root '
             'body position. Keyframe root heights are moved to keep each keyframe\'s nominal foot clearance.'},
            {'item': 'mesh inertia', 'engine': 'MuJoCo computes the talus, toes and patella inertias from the scaled meshes with the shipped legacy '
             'rule; densities are set so their masses are exactly k_mass x nominal', 'note': chk['inertia_tests']['mesh_rule_note']},
        ],
        'measured': {
            'body_table': {k: bt[k] for k in ('records', 'checks_pass', 'errors', 'distinct_fingerprints', 'max_rel_err',
                                              'key_clearance_max_abs_err_m', 'contact_ok_all', 'vmax_ok_all', 'passive_drop_finite_all',
                                              'passive_drop_bodies_with_warnings', 'lengthrange_ratio_over_segment_scale',
                                              'footprint_ratio_over_s_kf', 'head_height_ratio_over_s',
                                              'normalised_length_out_of_range_key0_max', 'leg_length_m_range', 'build_s', 'cpu_seconds_bodies')},
            'uniform_scale_tests': chk['uniform_scale_tests'],
            'inertia_tests_pass': chk['inertia_tests']['pass'],
            'inertia_box_errors': {'axis_aligned': chk['inertia_tests']['axis_aligned_box_rel_err'],
                                   'rotated_monte_carlo_2e6': chk['inertia_tests']['rotated_box_monte_carlo_rel_err']},
            'recorder_smoke_scaled_bodies': chk['recorder_smoke_scaled_bodies'],
            'first_check_run': {'all_pass': first['all_pass'], 'failed_item': 'inertia_tests (toes legacy mesh inertia 3.26e-5 against a 1e-5 bound)',
                                'kept_as': 'logs/PART-0B-CHECK.first-run.json'},
            'all_pass': chk['all_pass'],
        },
        'findings': [
            'MuJoCo compile-time length-range computation does not converge on the MyoLeg model with default options (actuator 29, recfem_r; other option sets fail on actuator 37, vasint_r); see the decision above.',
            'Shipped-model property, present before scaling: on the joint grid glmax3 is shorter than 0.98 x its shipped range start in 53% of '
            'configurations (all configurations at hip flexion -0.52 and +0.35 rad), vasmed in 50%, gasmed and gaslat exceed 1.02 x their range end '
            'in 3.1% and 1.6%. Normalised lengths stay inside [lmin, lmax] at keyframe 0 for every body. Relevant to G1/G4 realism, not to scaling.',
            'MJB sha256 is install-path dependent (part 0a finding); the register gives both the fingerprint (path-independent, for provenance) and '
            'the MJB sha256 of this install.',
            f"Each body builds in {bt['build_s']['median']:.2f} s median (single thread, two compiles and two 16,384-point length scans); the whole "
            'table took 2 min on 16 lanes.',
        ],
        'open_items_for_the_lead': [
            'Confirm the three engine interpretations (thigh/shank split, median-ratio length ranges, vmax in MuJoCo L0/s) or amend them through '
            'BINDING.json (item 6 lists S0 outputs) or a version 2 before the corpus is generated.',
            'Body vector of simulated rows (5.4, S3): the engine provides stature (table), mass (table) and a hip-to-ankle-centre leg length '
            f"({bt['leg_length_m_range'][0]:.3f} to {bt['leg_length_m_range'][1]:.3f} m), not the Plug-in Gait LegLength (anterior superior iliac "
            'spine to medial malleolus) of the measured static trials; a matched definition must be fixed before S3.',
            'G3c (environment C, MuJoCo 4.0.1, MuscleMimic legs and torso) needs its own segment map for this engine at G3c assembly; the engine '
            'is written against MjSpec and the MyoLeg body names.',
        ],
        'compute': {'core_seconds_body_table': bt['cpu_seconds_bodies'], 'wall_seconds_body_table_16_lanes': 121,
                    'note': 'plus about 15 core-minutes of probes and checks; total under 1 core-hour; at most 16 threads, CPUs 16-31'},
        'files_sha256': {},
    }
    names = ['body_scaling.py', 'build_bodies.py', 'part0b_check.py', 'run_build_lanes.sh', 'make_part0b_record.py',
             'diagnostics/probe_lengthrange_options.py', 'logs/PART-0B-CHECK.json', 'logs/PART-0B-CHECK.first-run.json',
             'logs/BODY-BUILD-REGISTER.json', 'logs/LR-OPTION-PROBES.txt', 'logs/part0b_check.log',
             'logs/build-lanes/run.log', 'logs/build-lanes/STARTED.txt', 'logs/build-lanes/FINISHED.txt']
    names += sorted(str(p.relative_to(s0)) for p in (s0 / 'logs' / 'build-lanes').glob('lane-*.jsonl'))
    rec['files_sha256'] = {n: sha(s0 / n) for n in names}
    out = s0 / 'S0-PART-0B-RECORD.json'
    out.write_text(json.dumps(rec, indent=1) + '\n')
    print(out, sha(out))


if __name__ == '__main__':
    main()

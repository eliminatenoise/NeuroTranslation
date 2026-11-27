"""Write S0-PART-0A-RECORD.json: corrections to the admitted protocol that touch S0, decisions fixed before the data
they govern exist, findings of part 0a, and the sha256 of every part 0a output. Standard library only.
Usage: python -I make_part0a_record.py <s0 dir> <private dir> <out json>"""
import hashlib, json, sys
from pathlib import Path

s0, priv, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rep = json.loads((s0 / 'PART-0A-REPORT.json').read_text())
body = json.loads((s0 / 'logs' / 'BODY-DESCRIPTORS-18.json').read_text())
facts = json.loads((s0 / 'logs' / 'LAB-FACTS.json').read_text())['summary']
dl = json.loads((s0 / 'logs' / 'DOWNLOADS-STATIC.json').read_text())
led = json.loads((s0 / 'LICENCE-LEDGER.json').read_text())
pol = [c for c in led['components'] if c['component'].startswith('published MyoLeg walking policy')][0]
contacts_note = 'steady-part foot load on toe bodies 0.94 (left heel never touches the floor)'

record = {
    'schema': 'physics-source-s0-part0a-record', 'protocol': 'physics-source v1, commit 77b9961, PROTOCOL.json sha256 6dc2af9f1b77c7e86ba86a607a57bccfb6de3da408571fb289a9f654cae4e13b',
    'scope': 'S0 part 0a: environments, licence ledger, static trials of the 18 training people, virtual Van Criekinge laboratory, '
             'one 20 s walk of the published policy through the task code, mechanics checks. Simulation and the 18 training people only.',
    'test_group_bytes_opened': 0, 'reserved_bytes_opened': 0, 'test_group_bound': False,
    'corrections_of_admitted_protocol_touching_S0': [
        {'item': 'published MyoLeg walking policy licence',
         'protocol_v1_says': 'no stated licence (sections 3, 7.5 G2, 14, owner decision 2; PROTOCOL.json data_sources[6] licence "not stated", class "unknown")',
         'verified': f"Apache-2.0: repository {pol['repository']} at revision {pol['revision']} declares license: apache-2.0 in its card metadata and README "
                     f"front matter, and its README licence section reads \"Apache 2.0, matching MyoHub/myosuite\". The repository's file record gives "
                     f"model_3000.pt sha256 {pol['checkpoint_sha256_from_repository']} ({pol['checkpoint_bytes']} bytes), the checkpoint this protocol pins.",
         'in_S0_records': 'licence class clean. The published policy, its walks, the unscreened control and G2 carry licence class clean in every S0 '
                          'manifest. The protocol text still keeps them private and scores-only; changing that, and whether G2 may count for the '
                          'go/no-go (v1 names only G4, G1 and G1-cal), is the lead\'s decision through BINDING.json or a version 2.',
         'evidence': 'private/licence-evidence (sha256 in LICENCE-LEDGER.json evidence_files_sha256)'},
        {'item': 'where the G1 go/no-go is decided',
         'protocol_v1_says': 'S0 under 10 core-hours, while the full G1 search (about 40 core-hours) is listed in S2',
         'in_S0_records': 'S0 decides it. S0 may spend what it needs, up to about 40 core-hours on top of the other S0 items (at most 16 threads, '
                          'CPUs 16-31), to run the G1 search on bodies B0000-B0127 and judge whether at least 128 bodies pass the frozen realism gate. '
                          'The generators-passed list of BINDING item 6 comes from S0; S2 only assembles the corpus from the S0 decision.'},
        {'item': 'G3c and the S* corpus (fixed before any G3c walk exists, so before S3)',
         'decision': 'G3c is licence-clean (MuscleMimic legs and torso, Apache-2.0 with NOTICE; Rajagopal MIT; Bruno MIT). If G3c passes its own gate '
                     '(at least 75% of its 32 bodies pass the per-walk criteria and the corpus criteria hold), its passing walks are pooled into the S* '
                     'corpus with the other passing clean generators, sampled generator then body as the protocol says. G3c does not count toward the '
                     '128-body go/no-go, which v1 reserves for G4, G1 or G1-cal. G3f (non-commercial) and G2 stay out of S*. To be recorded in BINDING item 6.'}],
    'findings': {
        'environments': {e: {'python': v['python'], 'mujoco': v['mujoco_runtime'], 'distributions': v['distributions'],
                             'non_permissive': list(v['non_permissive_or_unclassified'])} for e, v in led['environments'].items()},
        'pinned_model_files_match_protocol': {'myolegs_muscle.xml': led['environments']['A']['pinned_files_sha256'].get('models/leg/assets/myolegs_muscle.xml') == 'b998653f78e5ec8e932a7ff6a769a9d4a727cf68918da547c7e7ec4b155e1ef4',
                                              'myolegs_chain.xml': led['environments']['A']['pinned_files_sha256'].get('models/leg/assets/myolegs_chain.xml') == 'da7c4a13eec2abfedc683210972ea423d630461a56909bee2884e181e1bf1d97',
                                              'myofullbody.xml': led['environments']['C']['pinned_files_sha256'].get('model/body/myofullbody.xml') == '2701f343ff8407b03ada728426f0e4b8135bc63aa8857a31bad97aeebb68b914'},
        'compiled_model_hash': 'The MJB file of a compiled model embeds absolute asset paths, so its sha256 changes with the install folder '
                               '(myoLegWalk-v0 gives 0a4d0a9a... here and 485c76f5... in another install of the same pinned packages). '
                               'Provenance should use the path-independent fingerprint of vlab_record.model_fingerprint (every numeric model array except '
                               'the path buffer and its address arrays, plus the options): a24d3808fc4fdf51e89de113c9feba3b2c44a0e7c4b5cf56f34c6a6e19a028e3 '
                               'in both installs, and the same value under MyoSuite 3.1.0 / myo_sim 0.2.5 (environment B). Section 7.3\'s unit-factor check '
                               'should compare fingerprints.',
        'static_trials': {'downloaded': dl['members'], 'requests': dl['requests'], 'bytes_received': dl['bytes_received_total'],
                          'all_crc32_and_sizes_matched': dl['all_crc32_and_sizes_matched'],
                          'carry_Bodymass_Height_LegLength': body['with_mass'], 'note_static_without_analog': 'SUBJ043 static trial stores no analog data (no plate force); its PROCESSING values are present',
                          'plausibility_flags': {r['subject_code']: {'Height_mm': r['height_mm'], 'marker_height_mm': r['descriptive_marker_height_mm'], 'flags': r['plausibility_flags']}
                                                 for r in body['rows'] if r['plausibility_flags']},
                          'open_item': 'Protocol 5.4 takes PROCESSING values when present and has no plausibility rule. SUBJ047 Height 164.5 (likely cm) and '
                                       'SUBJ075 Height 1915 mm (markers give 1620 mm) would enter the body vector as recorded. The lead decides before the '
                                       'body vector is used in S3 (a version 2 rule such as "a PROCESSING value more than 10% from the marker estimate is '
                                       'treated as absent", or keep as is).'},
        'laboratory': {'plate_layout_in_54_walks': rep['plates']['measured_layouts_in_54_walks'], 'plates_equal_protocol_corners': rep['plates']['equal_to_protocol'],
                       'plate_normal_z_all_files': -1.0, 'sign_note': 'In all 54 training walks and the 17 static trials with analog data, -Fz (corner winding) equals ezc3d\'s upward force to 2e-13 N; no file-to-file sign difference was seen in these files.',
                       'walks_plus_x': round(facts['share_walking_plus_x'] * 54), 'walks_minus_x': 54 - round(facts['share_walking_plus_x'] * 54),
                       'walking_line_y_mm': {k: round(v['mean'], 1) for k, v in facts['sacrum_y_over_plates_mm'].items()},
                       'plate3_zeroed_channel_walks': facts['plates']['3']['zeroed_channel_walks'],
                       'plate4_unloaded_offset_n_range': [round(facts['plates']['4']['offset_n']['min'], 1), round(facts['plates']['4']['offset_n']['max'], 1)],
                       'plate3_live_offset_n_min': round(facts['plates']['3']['offset_n']['min'], 1),
                       'consequence': 'Plate 4 carries load in all 54 walks but yields 0.30 confirmed new-load onsets per walk, because its unloaded offset often '
                                      'lies outside -10..+10 N; live plate-3 channels sit near -30 N. The virtual laboratory draws these measured (offset, SD) pairs '
                                      'per plate, so the same label losses appear in simulation. Whether the walking-scale adapter removes offsets must be checked at binding.',
                       'marker_spectra_minus60db_hz': {k: v['first_freq_below_minus60db_hz'] for k, v in facts['marker_spectra'].items()},
                       'simulated_marker_cutoff_hz_provisional': rep['markers']['cutoff_hz_provisional']},
        'policy_walk': {'seconds': rep['walk']['sim_time_s'], 'fell': rep['walk']['fell_terminated'], 'gait': rep['descriptive']['policy_walk_gait'],
                        'contacts': contacts_note,
                        'loaded_plate_peak_over_bw': {'simulated': rep['descriptive']['loaded_plate_peak_over_bw_simulated'],
                                                      'measured_18_training_people': rep['descriptive']['loaded_plate_peak_over_bw_measured']},
                        'note': 'Descriptive only; the realism gate is frozen later in S0. As expected for the unscreened control, its peaks (median 2.4 BW per stance), '
                                'double support (9.7% of the stride) and flight (0.8% of samples) lie outside the protocol\'s fixed per-walk thresholds.'},
        'virtual_laboratory_and_task': {
            'traversals_used': rep['task']['simulated']['traversals'], 'traversal_dropped_past_walk_end': sum(1 for t in rep['traversals'] if not t['used']),
            'mechanics_passed': rep['mechanics']['passed'], 'impulse_closure_whole_walk': rep['mechanics']['impulse_closure_whole_walk'],
            'impulse_closure_worst_traversal': max(t['impulse_closure'] for t in rep['traversals'] if t['used']),
            'non_foot_floor_contacts': rep['mechanics']['non_foot_floor_contacts'], 'external_force_steps': rep['mechanics']['applied_body_force_steps'] + rep['mechanics']['applied_joint_force_steps'],
            'row_schema_equal_measured_vs_simulated': rep['task']['schemas_equal'],
            'task_code_equal_to_earlier_vc_adapter': rep['task']['equal_to_earlier_adapter'],
            'future_replacement': rep['task']['future_replacement'],
            'adapter_status': 'The walking-scale adapter is not committed. The task code is the protocol\'s own definition (section 6), checked bit-equal '
                              'against the earlier Van Criekinge adapter on all 54 training walks and all 6 traversals. The adapter check (schema, units, issue '
                              'grid, labels, future replacement) must be repeated at binding with the committed walking-scale adapter imported by sha256.'}},
    'walking_scale_status': {
        'seen': 'branch walking-scale-protocol, commit 0640aef (PROTOCOL.md task section read as text only; no allocation list, test code or data read)',
        'adapter_committed': False, 'adapter_due_in': 'its code commit C1b',
        'differences_from_physics_source_section_6': ['rows for plates 1 and 2 only (physics-source v1 defines plates 1-4); plates 3-4 rows then drop at binding and are listed in BINDING.json',
                                                       'no marker inputs admitted, so physics-source variant K (lag-guarded heel/toe markers) applies'],
        'same_as_section_6': 'issue grid t = 199 + 20k, ten 20 ms force bins, force = Fz x plate normal z (-1), plate-state rule, new-load rule and 100 ms impulse',
        'consequence_for_part_0a': 'the plate-3 zeroed channels and plate-4 offsets above stop mattering for the primary task if only plates 1-2 are used; the task-code checks here cover all four plates, plates 1-2 included'},
    'not_done_in_part_0a': ['simulated EMG (CR-EMG; MyoGen timing)', 'body-scaling engine', 'G4, G1, G3c generators', 'training-people envelope and GATE-THRESHOLDS.json',
                            'marker-spectrum cutoff rule for variant K (only a provisional simulated-marker cutoff here)'],
    'download_script_note': 'download_static.py ran as sha256 ebeb79f9e5abf860fdb50529a530c3fd7428b3a609b0f8c91e20a5a88cd94046; the kept version differs only '
                            'by replacing a no-op conditional expression around urllib.request.urlopen with the plain call. It was not re-run (no second download).',
}
outputs = {}
for p in sorted(list(s0.glob('*.json')) + list((s0 / 'logs').glob('*.json')) + list((s0 / 'logs').glob('*.txt')) + list((s0 / 'env').glob('*.json'))):
    if p.name != out.name:
        outputs[str(p.relative_to(s0))] = sha(p)
for p in sorted(list((priv / 'sim' / 'policy-walk-20s-final').iterdir()) + list((priv / 'static-trials').iterdir()) + list((priv / 'policy').iterdir())):
    outputs['private/' + str(p.relative_to(priv))] = sha(p)
record['outputs_sha256'] = outputs
out.write_text(json.dumps(record, indent=1) + '\n')
print(json.dumps({k: record[k] for k in ('corrections_of_admitted_protocol_touching_S0',)}, indent=1)[:1500])
print(len(outputs), 'outputs hashed')

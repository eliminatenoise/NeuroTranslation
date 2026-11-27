"""Freeze the plates 1-2 realism gate as GATE-THRESHOLDS-P12.json (lead decision 3 in LEAD-DECISIONS.json).

Decision 3: the realism gate that judges every generator uses plates 1 and 2 only, the plates the bound walking-scale
adapter scores; its data-derived thresholds come from the 18 training people's plate 1-2 data by the same rules as
GATE-THRESHOLDS.json (PROTOCOL.md 7.7, 10% widening). GATE-THRESHOLDS.json (plates 1-4) stays as a record.

Environment T (ezc3d, NumPy). Reads the 54 local walk files of the 18 training people (each checked against its
PROTOCOL.json sha256 first), their static-trial body weights (BODY-DESCRIPTORS-18.json) and the walk-plate unloaded
offsets (LAB-FACTS.json). No other measured file, no test-group or reserved byte. Written before any G4 walk exists.

The rules are those of gate_thresholds.py, whose functions are imported unchanged; only the plates differ:
- Joint box: issue rows of the section-6 task code (task_definition.py) for plates 1 and 2 whose 200 ms history mean is
  at least 20 N and whose 100 ms impulse is defined; features mean 200 ms force / BW, largest 20 ms bin / BW and
  100 ms impulse / BW; P5 and P95 per feature with people weighted equally, widened by 10% of their magnitude outward.
  The issue grid, 20 ms means and impulse equal those of the committed walking-scale adapter (BINDING.md, revision 1).
  Its six-EMG-channel row mask (BINDING.md A3, open question 1) is not applied: all 18 people give rows.
- Stance time: complete one-foot loaded runs (offset-corrected force at or above 20 N, longer than 100 ms, inside the
  walk) of plates 1 and 2; bounds [0.9 x P1, 1.1 x P99] with people weighted equally.
- Onset rate: confirmed new-load onsets per walk on plates 1 and 2; per person the mean over that person's walks; the
  range over people widened by 10% of its magnitude outward, per plate.
Fixed thresholds are copied from PROTOCOL.json simulation.realism_gate.

Reported, not frozen: the plates 1-4 values of GATE-THRESHOLDS.json beside the new ones, and the same plates 1-2
numbers without the three people whose walks lack a named EMG channel (SUBJ011, SUBJ066, SUBJ115; BINDING.md A2).

Usage: python -I gate_thresholds_p12.py <PROTOCOL.json> <BODY-DESCRIPTORS-18.json> <LAB-FACTS.json>
                                        <LEAD-DECISIONS.json> <GATE-THRESHOLDS.json> <out GATE-THRESHOLDS-P12.json>
"""
import datetime
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate_thresholds as gt  # noqa: E402
import task_definition as task  # noqa: E402
import vc_read  # noqa: E402

PLATES = (1, 2)
NOT_Q6 = ('SUBJ011', 'SUBJ066', 'SUBJ115')
NAMES = ['mean_200ms_force_over_bw', 'largest_20ms_bin_over_bw', 'impulse_100ms_over_bw']


def box_of(X, people):
    w = gt.person_weights(people)
    box = {}
    for i, nm in enumerate(NAMES):
        p5, p95 = gt.wquantile(X[:, i], w, 0.05), gt.wquantile(X[:, i], w, 0.95)
        box[nm] = {'p05_people_equal': p5, 'p95_people_equal': p95, 'low': gt.widen_low(p5), 'high': gt.widen_high(p95),
                   'p05_pooled': float(np.percentile(X[:, i], 5)), 'p95_pooled': float(np.percentile(X[:, i], 95)),
                   'unit': 'body weights' if 'impulse' not in nm else 'body weight x s'}
    lo = np.array([box[n]['low'] for n in NAMES])
    hi = np.array([box[n]['high'] for n in NAMES])
    inside = np.all((X >= lo) & (X <= hi), axis=1)
    by_person = {pp: float(inside[people == pp].mean()) for pp in np.unique(people)}
    return box, inside, by_person


def stance_of(stances):
    kinds = np.array([s[5] for s in stances])
    pe_all = np.array([s[0] for s in stances])
    t_all = np.array([s[3] for s in stances])
    pk_all = np.array([s[4] for s in stances])
    one = kinds == 'one_foot'
    pe, t, pk = pe_all[one], t_all[one], pk_all[one]
    sw = gt.person_weights(pe)
    p1, p99 = gt.wquantile(t, sw, 0.01), gt.wquantile(t, sw, 0.99)
    by_plate = {str(k): int(sum(1 for s in stances if s[2] == k and s[5] == 'one_foot')) for k in PLATES}
    return {'runs_all': int(len(t_all)), 'one_foot_stances': int(one.sum()), 'one_foot_stances_by_plate': by_plate,
            'two_feet_runs': int((kinds == 'two_feet').sum()), 'no_foot_marker_runs': int((kinds == 'no_foot_marker').sum()),
            'people_with_one_foot_stances': int(len(set(pe))),
            'p01_people_equal_s': p1, 'p99_people_equal_s': p99, 'low_s': gt.widen_low(p1), 'high_s': gt.widen_high(p99),
            'median_people_equal_s': gt.wquantile(t, sw, 0.5),
            'p01_pooled_s': float(np.percentile(t, 1)), 'p99_pooled_s': float(np.percentile(t, 99)),
            'min_s': float(t.min()), 'max_s': float(t.max()),
            'peak_over_bw_people_equal_one_foot': {'p01': gt.wquantile(pk, sw, 0.01), 'median': gt.wquantile(pk, sw, 0.5),
                                                   'p99': gt.wquantile(pk, sw, 0.99), 'max': float(pk.max())}}


def onset_of(onsets):
    per_person = {}
    for subj, cnt in onsets:
        per_person.setdefault(subj, []).append(cnt)
    R = np.array([np.mean(v, axis=0) for v in per_person.values()])
    W_ = np.array([c for _, c in onsets])
    out = {}
    for j, k in enumerate(PLATES):
        mn, mx = float(R[:, j].min()), float(R[:, j].max())
        out[str(k)] = {'per_person_mean_min': mn, 'per_person_mean_max': mx, 'low': gt.widen_low(mn), 'high': gt.widen_high(mx),
                       'per_walk_min': int(W_[:, j].min()), 'per_walk_max': int(W_[:, j].max()),
                       'people_equal_mean': float(R[:, j].mean()), 'people': int(len(R))}
    return out


def main(proto_p, body_p, facts_p, decisions_p, gate14_p, out_p):
    proto = json.loads(Path(proto_p).read_bytes())
    body = json.loads(Path(body_p).read_text())
    facts = json.loads(Path(facts_p).read_text())
    dec = json.loads(Path(decisions_p).read_text())
    g14 = json.loads(Path(gate14_p).read_text())
    d3 = [d for d in dec['decisions'] if d['number'] == 3][0]['text']
    assert d3.startswith('The realism gate that judges every generator uses plates 1 and 2 only')
    assert g14['protocol']['PROTOCOL.json_sha256'] == gt.sha(proto_p)
    members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
    assert len(members) == 54
    bw_of = {r['subject_code']: r['body_weight_n'] for r in body['rows']}
    assert len(bw_of) == 18 and all(v and v > 0 for v in bw_of.values())
    offs = {(w['subject_code'], w['trial']): [pl['offset_n'] for pl in w['plates']] for w in facts['walks']}

    feats, feat_people, stances, onsets, per_walk = [], [], [], [], []
    for mm in members:
        p = vc_read.walk_path(mm['archive_member'])
        assert vc_read.sha256(p) == mm['decoded_sha256'], mm['archive_member']
        wk = vc_read.read(p, with_platform_check=False)
        f = wk['force_up_n']
        subj = mm['subject_code']
        bw = bw_of[subj]
        rows = task.walk_rows(f)
        hist = rows['force_bins_n'].mean(axis=1)
        sel = rows['inputs_ok'] & (hist >= gt.LOADED_N) & np.isfinite(rows['impulse_ns']) & np.isin(rows['plate'], PLATES)
        x = np.column_stack([hist[sel] / bw, rows['force_bins_n'][sel].max(axis=1) / bw, rows['impulse_ns'][sel] / bw])
        feats.append(x)
        feat_people += [subj] * len(x)
        ev = [e for e in gt.stance_events(f, wk['markers_mm'], wk['plate_rect_mm'], offs[(subj, mm['author_trial_index'])])
              if e[0] in PLATES]
        for (pl, a, L, pk, kind) in ev:
            stances.append((subj, mm['author_trial_index'], pl, L / 1000.0, pk / bw, kind))
        _, ons = task.plate_states(f, np.isfinite(f))
        cnt = [int(len(ons[k - 1])) for k in PLATES]
        onsets.append((subj, cnt))
        per_walk.append({'subject_code': subj, 'trial': mm['author_trial_index'], 'samples': int(len(f)), 'box_rows': int(len(x)),
                         'box_rows_by_plate': {str(k): int((sel & (rows['plate'] == k)).sum()) for k in PLATES},
                         'plate_runs': len(ev),
                         'one_foot_stances': [[e[0], e[2]] for e in ev if e[4] == 'one_foot'],
                         'two_feet_runs': [[e[0], e[2]] for e in ev if e[4] == 'two_feet'],
                         'no_foot_marker_runs': [[e[0], e[2]] for e in ev if e[4] == 'no_foot_marker'],
                         'onsets_per_plate': {str(k): c for k, c in zip(PLATES, cnt)}})
    X = np.vstack(feats)
    people = np.asarray(feat_people)
    assert len(set(people)) == 18
    box, inside, inside_people = box_of(X, people)
    stance = stance_of(stances)
    onset = onset_of(onsets)

    # reported, not frozen: the same numbers without the three people whose walks lack a named EMG channel
    keep = ~np.isin(people, NOT_Q6)
    box15, inside15, _ = box_of(X[keep], people[keep])
    stance15 = stance_of([s for s in stances if s[0] not in NOT_Q6])
    onset15 = onset_of([o for o in onsets if o[0] not in NOT_Q6])

    gate = proto['simulation']['realism_gate']
    frozen = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    g14_box = g14['per_generator']['joint_box']['features']
    g14_on = g14['per_generator']['onset_rate_per_traversal']['plates']
    out = {
        'schema': 'physics-source-gate-thresholds-p12-v1',
        'frozen_at_utc': frozen,
        'protocol': {'version': 1, 'PROTOCOL.json_sha256': gt.sha(proto_p), 'section': '7.7'},
        'authority': {'LEAD-DECISIONS.json_sha256': gt.sha(decisions_p), 'decision': 3, 'text': d3},
        'replaces_for_judging': {'file': 'GATE-THRESHOLDS.json', 'sha256': gt.sha(gate14_p), 'frozen_at_utc': '2026-11-27T13:47:39Z',
                                 'status': 'kept as a record (plates 1-4); judges no generator'},
        'frozen_before': 'any G4 walk exists. Existing G4 outputs are the S0 part 0e references and controller trials on the nominal body, all fallen within 2.02 s; none was judged against a gate file and none gives gate rows (no steady part).',
        'plates': list(PLATES),
        'source_people': sorted(bw_of), 'people': 18, 'walks': 54,
        'inputs_sha256': {'BODY-DESCRIPTORS-18.json': gt.sha(body_p), 'LAB-FACTS.json': gt.sha(facts_p),
                          'gate_thresholds_p12.py': gt.sha(__file__), 'gate_thresholds.py': gt.sha(HERE / 'gate_thresholds.py'),
                          'task_definition.py': gt.sha(HERE / 'task_definition.py'), 'vc_read.py': gt.sha(HERE / 'vc_read.py')},
        'walk_files_sha256_checked': True,
        'body_weight': 'static-trial Bodymass x 9.81 m/s^2 for all 18 people (BODY-DESCRIPTORS-18.json); lead decision 7 changes heights only',
        'widening': '10% of each bound magnitude outward: low - 0.1 |low|, high + 0.1 |high| (for positive bounds the 0.9 x P1 and 1.1 x P99 form of PROTOCOL.md 7.7)',
        'percentiles': 'people weighted equally (each person total weight 1); pooled values reported',
        'rows': 'task_definition.py issue rows of plates 1 and 2 (issue grid, 20 ms means and impulse as in the committed walking-scale adapter); the adapter six-EMG-channel row mask is not applied, so all 18 people give rows',
        'per_walk': {
            'fixed': gate['per_walk'],
            'no_fall': {'pelvis_fraction_of_standing_height': 0.6, 'min_steady_s': 8.0, 'non_foot_floor_contact': 'none'},
            'speed_m_s': gate['per_walk']['speed_m_s'],
            'cadence_steps_min': gate['per_walk']['cadence_steps_min'],
            'peak_foot_force_bw': gate['per_walk']['peak_foot_force_bw'],
            'stance_time_s': {'low': stance['low_s'], 'high': stance['high_s'],
                              'source': 'one-foot stances on plates 1 and 2 of the 18 training people',
                              'rule': 'median per-foot stance time and at least 90% of stances within [low, high]'},
            'double_support_fraction_of_stride': gate['per_walk']['double_support_fraction_of_stride'],
            'both_feet_below_20N_fraction_max': gate['per_walk']['both_feet_below_20N_fraction_max'],
            'momentum_closure_max': gate['per_walk']['momentum_closure_max'],
            'tracking_residual_rms_max_bw': gate['per_walk']['tracking_residual_rms_max_bw'],
            'steady_part': 'from 2 s to the end of the 12 s walk (or to a fall)',
            'per_foot_quantities': 'simulated per-foot floor force, as in GATE-THRESHOLDS.json (no plate restriction applies to a simulated foot)',
            'body_passes': gate['body_passes']},
        'per_generator': {
            'joint_box': {'rows': 'simulated issue rows of plates 1 and 2 only (virtual-laboratory traversals through task_definition.py, plate 1 or 2) of passing walks, with 200 ms history mean >= 20 N and a defined 100 ms impulse; plate 3 and 4 rows enter no criterion',
                          'features': box, 'min_share_inside_jointly': 0.5,
                          'heel_feature': 'not used: walking-scale admits no marker inputs',
                          'measured_rows': int(len(X)),
                          'measured_rows_by_plate': {str(k): int(sum(w['box_rows_by_plate'][str(k)] for w in per_walk)) for k in PLATES},
                          'measured_share_inside_jointly_pooled': float(inside.mean()),
                          'measured_share_inside_jointly_people_equal': float(np.mean(list(inside_people.values()))),
                          'measured_share_inside_by_person': inside_people},
            'onset_rate_per_traversal': {'rule': 'for plates 1 and 2, the generator mean of confirmed onsets per traversal within [low, high]; plates 3 and 4 are not gated',
                                         'plates': onset},
            'reported_not_gated': gate['per_generator']['reported_not_gated']},
        'stance_time_source': stance,
        'reported_not_frozen': {
            'plates_1_4_record_values': {
                'stance_time_s': [g14['per_walk']['stance_time_s']['low'], g14['per_walk']['stance_time_s']['high']],
                'joint_box': {k: [g14_box[k]['low'], g14_box[k]['high']] for k in NAMES},
                'onset_rate_per_traversal': {k: [v['low'], v['high']] for k, v in g14_on.items()}},
            'plates_1_2_without_SUBJ011_SUBJ066_SUBJ115': {
                'why': 'their walks lack a named EMG channel, so the committed walking-scale reader gives them no rows (BINDING.md A2)',
                'people': 15,
                'stance_time_s': [stance15['low_s'], stance15['high_s']],
                'joint_box': {k: [box15[k]['low'], box15[k]['high']] for k in NAMES},
                'measured_share_inside_jointly_pooled': float(inside15.mean()),
                'onset_rate_per_traversal': {k: [v['low'], v['high']] for k, v in onset15.items()}}},
        'go_no_go': gate['go_no_go'],
        'per_walk_counts': per_walk,
    }
    Path(out_p).write_text(json.dumps(out, indent=1) + '\n')
    brief = {'frozen_at_utc': frozen, 'stance_time_s': [stance['low_s'], stance['high_s']],
             'box': {k: [v['low'], v['high']] for k, v in box.items()},
             'measured_inside': [out['per_generator']['joint_box']['measured_share_inside_jointly_pooled'],
                                 out['per_generator']['joint_box']['measured_share_inside_jointly_people_equal']],
             'onset': {k: [v['low'], v['high']] for k, v in onset.items()},
             'stance': {k: v for k, v in stance.items()}, 'reported_not_frozen': out['reported_not_frozen']}
    print(json.dumps(brief, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:7])

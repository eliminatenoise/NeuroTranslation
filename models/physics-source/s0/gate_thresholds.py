"""Freeze the realism gate (PROTOCOL.md 7.7) as GATE-THRESHOLDS.json, from the 18 known training people only.

Environment T (ezc3d, NumPy). Reads the 54 local walk files of the 18 training people (each checked against its
PROTOCOL.json sha256 first) and their static-trial body weights (BODY-DESCRIPTORS-18.json). No other measured file,
no test-group or reserved byte. Written before any corpus walk of any generator is judged.

Data-derived thresholds (protocol: "from the 18 training people of section 5.2 only, widened by 10%"):
- Stance time: a plate stance is a complete loaded run of one live plate channel (upward vertical force, minus that
  walk's unloaded plate offset from LAB-FACTS.json, at or above 20 N, starting and ending inside the walk, longer
  than 100 ms; the design-stage rule of the protocol's envelope) that one foot alone makes: at no marker frame of the
  run do both feet stand over the plate (a grounded heel or toe marker, below 100 mm and slower than 0.6 m/s
  horizontally, inside the plate rectangle), and at least one frame has one foot standing over it. The offset is
  removed because plate 4 rests at up to +28 N unloaded, which would merge whole walks into one "stance". Runs that both feet load in
  turn (two stances merged on one plate) or that no marker places a foot on are not stances; they are counted and
  reported. Bounds [0.9 x P1, 1.1 x P99] as the protocol writes them (the 0.9 and 1.1 are the 10% widening). The
  all-runs version (first computed; it pools two-foot plate loadings up to 1.7 s) is reported, not used.
- Joint box: issue rows of the section-6 task code (task_definition.py, plates 1-4) whose 200 ms history mean is at
  least 20 N and whose 100 ms impulse is defined; features mean 200 ms force / BW, largest 20 ms bin / BW and
  100 ms impulse / BW; P5 and P95 per feature, widened by 10% of their magnitude outward: [P5 - 0.1 |P5|,
  P95 + 0.1 |P95|] (equal to [0.9 x P5, 1.1 x P95] for positive values, the stance-time form; the impulse P5 is
  slightly negative because of plate offsets, and 0.9 x P5 would narrow it).
  No heel feature: the committed walking-scale protocol admits no marker inputs (its PROTOCOL.md: "No marker inputs
  are admitted here").
- Onset rate: confirmed new-load onsets (task_definition.plate_states) per walk and plate; per person the mean over
  that person's walks; range over people widened the same way, per plate.
Percentiles weight people equally (each person's events or rows carry total weight 1); pooled values are reported too.

Fixed thresholds are copied from PROTOCOL.json simulation.realism_gate.per_walk.

Usage: python -I gate_thresholds.py <PROTOCOL.json> <BODY-DESCRIPTORS-18.json> <LAB-FACTS.json> <out GATE-THRESHOLDS.json>
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import task_definition as task  # noqa: E402
import vc_read  # noqa: E402

LOADED_N = 20.0
MIN_STANCE_MS = 100
WIDEN = 0.1
FOOT_MARGIN_MM = 0.0
GROUND_Z_MM = 100.0
GROUND_SPEED_M_S = 0.6
G = 9.81


def widen_low(x):
    return x - WIDEN * abs(x)


def widen_high(x):
    return x + WIDEN * abs(x)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def wquantile(values, weights, q):
    """Weighted quantile (midpoint rule on the weighted empirical CDF, linear interpolation)."""
    v = np.asarray(values, float)
    w = np.asarray(weights, float)
    o = np.argsort(v, kind='stable')
    v, w = v[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(q, c, v))


def person_weights(people):
    people = np.asarray(people)
    w = np.zeros(len(people))
    for p in np.unique(people):
        sel = people == p
        w[sel] = 1.0 / sel.sum()
    return w


def feet_over(markers, rect, frames):
    """For each marker frame, which feet (0 left, 1 right) stand over the widened plate rectangle: a heel or toe marker
    that is grounded (below 100 mm and moving under 0.6 m/s horizontally, central difference at 100 Hz) lies inside it.
    The swing foot passes over the stance plate in the air, so position alone would count it."""
    x0, x1, y0, y1 = rect
    x0, x1, y0, y1 = x0 - FOOT_MARGIN_MM, x1 + FOOT_MARGIN_MM, y0 - FOOT_MARGIN_MM, y1 + FOOT_MARGIN_MM
    out = np.zeros((len(frames), 2), dtype=bool)
    for side, pre in enumerate('LR'):
        for nm in (pre + 'HEE', pre + 'TOE'):
            mk = markers.get(nm)
            if mk is None:
                continue
            v = np.full(len(mk), np.inf)
            if len(mk) > 2:
                v[1:-1] = np.linalg.norm(mk[2:, :2] - mk[:-2, :2], axis=1) / 2.0 * 100.0 / 1000.0   # m/s
            fr = np.clip(frames, 0, len(mk) - 1)
            xyz = mk[fr]
            ok = np.isfinite(xyz).all(axis=1) & (xyz[:, 2] < GROUND_Z_MM) & (v[fr] < GROUND_SPEED_M_S)
            out[:, side] |= ok & (xyz[:, 0] >= x0) & (xyz[:, 0] <= x1) & (xyz[:, 1] >= y0) & (xyz[:, 1] <= y1)
    return out


def stance_events(f, markers, rects, offsets=None):
    """Complete loaded runs (>= 20 N) of each live plate channel, longer than 100 ms:
    (plate, start, samples, peak N, kind) with kind 'one_foot', 'two_feet' or 'no_foot_marker'."""
    out = []
    n = len(f)
    for k in range(f.shape[1]):
        col = f[:, k]
        if np.all(col == 0.0):
            continue
        if offsets is not None and offsets[k] is not None:
            col = col - offsets[k]
        above = np.isfinite(col) & (col >= LOADED_N)
        d = np.diff(np.concatenate(([0], above.astype(np.int8), [0])))
        for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            if a == 0 or b == n:
                continue
            if b - a > MIN_STANCE_MS:
                frames = np.unique(np.arange(a, b) // 10)
                on = feet_over(markers, rects[k], frames)
                kind = 'two_feet' if on.all(axis=1).any() else ('one_foot' if on.any() else 'no_foot_marker')
                out.append((k + 1, int(a), int(b - a), float(col[a:b].max()), kind))
    return out


def main(proto_p, body_p, facts_p, out_p):
    proto = json.loads(Path(proto_p).read_bytes())
    body = json.loads(Path(body_p).read_text())
    facts = json.loads(Path(facts_p).read_text())
    members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
    assert len(members) == 54
    bw_of = {r['subject_code']: r['body_weight_n'] for r in body['rows']}
    assert len(bw_of) == 18 and all(v and v > 0 for v in bw_of.values())

    feats, feat_people, feat_plate = [], [], []
    stances = []
    onsets = []
    per_walk = []
    offs = {(w['subject_code'], w['trial']): [pl['offset_n'] for pl in w['plates']] for w in facts['walks']}
    for mm in members:
        p = vc_read.walk_path(mm['archive_member'])
        assert vc_read.sha256(p) == mm['decoded_sha256'], mm['archive_member']
        wk = vc_read.read(p, with_platform_check=False)
        f = wk['force_up_n']
        subj = mm['subject_code']
        bw = bw_of[subj]
        rows = task.walk_rows(f)
        hist = rows['force_bins_n'].mean(axis=1)
        sel = rows['inputs_ok'] & (hist >= LOADED_N) & np.isfinite(rows['impulse_ns'])
        x = np.column_stack([hist[sel] / bw, rows['force_bins_n'][sel].max(axis=1) / bw, rows['impulse_ns'][sel] / bw])
        feats.append(x)
        feat_people += [subj] * len(x)
        feat_plate.append(rows['plate'][sel])
        ev = stance_events(f, wk['markers_mm'], wk['plate_rect_mm'], offs[(subj, mm['author_trial_index'])])
        for (pl, a, L, pk, kind) in ev:
            stances.append((subj, mm['author_trial_index'], pl, L / 1000.0, pk / bw, kind))
        _, ons = task.plate_states(f, np.isfinite(f))
        onsets.append((subj, [int(len(o)) for o in ons]))
        per_walk.append({'subject_code': subj, 'trial': mm['author_trial_index'], 'samples': int(len(f)),
                         'box_rows': int(len(x)), 'plate_runs': len(ev),
                         'one_foot_stances': [[e[0], e[2]] for e in ev if e[4] == 'one_foot'],
                         'two_feet_runs': [[e[0], e[2]] for e in ev if e[4] == 'two_feet'],
                         'no_foot_marker_runs': [[e[0], e[2]] for e in ev if e[4] == 'no_foot_marker'], 'onsets_per_plate': [int(len(o)) for o in ons]})
    X = np.vstack(feats)
    people = np.asarray(feat_people)
    plates = np.concatenate(feat_plate)
    w = person_weights(people)
    names = ['mean_200ms_force_over_bw', 'largest_20ms_bin_over_bw', 'impulse_100ms_over_bw']
    box = {}
    for i, nm in enumerate(names):
        p5, p95 = wquantile(X[:, i], w, 0.05), wquantile(X[:, i], w, 0.95)
        box[nm] = {'p05_people_equal': p5, 'p95_people_equal': p95, 'low': widen_low(p5), 'high': widen_high(p95),
                   'p05_pooled': float(np.percentile(X[:, i], 5)), 'p95_pooled': float(np.percentile(X[:, i], 95)),
                   'unit': 'body weights' if 'impulse' not in nm else 'body weight x s'}
    lo = np.array([box[n]['low'] for n in names])
    hi = np.array([box[n]['high'] for n in names])
    inside = np.all((X >= lo) & (X <= hi), axis=1)
    inside_people = {pp: float(inside[people == pp].mean()) for pp in np.unique(people)}

    # plates 1-2 only (walking-scale uses plates 1 and 2; reported, not the frozen rule)
    s12 = plates <= 2
    box12 = {nm: {'p05_people_equal': wquantile(X[s12, i], person_weights(people[s12]), 0.05),
                  'p95_people_equal': wquantile(X[s12, i], person_weights(people[s12]), 0.95)} for i, nm in enumerate(names)}

    kinds = np.array([s[5] for s in stances])
    st_people_all = np.array([s[0] for s in stances])
    st_t_all = np.array([s[3] for s in stances])
    st_pk_all = np.array([s[4] for s in stances])
    one = kinds == 'one_foot'
    st_people, st_t, st_pk = st_people_all[one], st_t_all[one], st_pk_all[one]
    sw = person_weights(st_people)
    p1, p99 = wquantile(st_t, sw, 0.01), wquantile(st_t, sw, 0.99)
    swa = person_weights(st_people_all)
    stance = {'definition': 'complete run of one live plate channel at or above 20 N, starting and ending inside the walk, longer than 100 ms, made by one foot alone (grounded heel/toe markers: z < 100 mm, horizontal speed < 0.6 m/s, inside the plate rectangle); force minus the walk-plate unloaded offset (LAB-FACTS.json)',
              'runs_all': int(len(st_t_all)), 'one_foot_stances': int(one.sum()),
              'two_feet_runs': int((kinds == 'two_feet').sum()), 'no_foot_marker_runs': int((kinds == 'no_foot_marker').sum()),
              'people_with_one_foot_stances': int(len(set(st_people))),
              'p01_people_equal_s': p1, 'p99_people_equal_s': p99,
              'low_s': widen_low(p1), 'high_s': widen_high(p99),
              'median_people_equal_s': wquantile(st_t, sw, 0.5),
              'p01_pooled_s': float(np.percentile(st_t, 1)), 'p99_pooled_s': float(np.percentile(st_t, 99)),
              'min_s': float(st_t.min()), 'max_s': float(st_t.max()),
              'reported_all_runs_not_used': {'p01_people_equal_s': wquantile(st_t_all, swa, 0.01),
                                             'p99_people_equal_s': wquantile(st_t_all, swa, 0.99),
                                             'two_feet_run_s': sorted(float(v) for v in st_t_all[kinds == 'two_feet'])},
              'peak_over_bw_people_equal_one_foot': {'p01': wquantile(st_pk, sw, 0.01), 'median': wquantile(st_pk, sw, 0.5),
                                                     'p99': wquantile(st_pk, sw, 0.99), 'max': float(st_pk.max())}}

    on_people = {}
    for subj, cnt in onsets:
        on_people.setdefault(subj, []).append(cnt)
    per_person_rate = {s: np.mean(v, axis=0) for s, v in on_people.items()}
    R = np.array(list(per_person_rate.values()))
    W_ = np.array([c for _, c in onsets])
    onset = {}
    for k in range(4):
        mn, mx = float(R[:, k].min()), float(R[:, k].max())
        onset[str(k + 1)] = {'per_person_mean_min': mn, 'per_person_mean_max': mx, 'low': widen_low(mn), 'high': widen_high(mx),
                             'per_walk_min': int(W_[:, k].min()), 'per_walk_max': int(W_[:, k].max()),
                             'people_equal_mean': float(R[:, k].mean())}

    gate = proto['simulation']['realism_gate']
    pairs = {}
    for wk in facts['walks']:
        for pl in wk['plates']:
            if pl['offset_n'] is not None:
                pairs.setdefault(str(pl['plate']), []).append([pl['offset_n'], pl['sd_n']])
    out = {
        'schema': 'physics-source-gate-thresholds-v1',
        'protocol': {'version': 1, 'PROTOCOL.json_sha256': sha(proto_p), 'section': '7.7'},
        'frozen_before': 'any corpus walk of any generator is judged (S0 part 0e); G1 and planar-fallback walks recorded in part 0c were judged only on fixed criteria before this file',
        'source_people': sorted(bw_of), 'people': 18, 'walks': 54,
        'inputs_sha256': {'BODY-DESCRIPTORS-18.json': sha(body_p), 'LAB-FACTS.json': sha(facts_p),
                          'gate_thresholds.py': sha(__file__), 'task_definition.py': sha(HERE / 'task_definition.py'),
                          'vc_read.py': sha(HERE / 'vc_read.py')},
        'walk_files_sha256_checked': True,
        'body_weight': 'static-trial Bodymass x 9.81 m/s^2 for all 18 people (BODY-DESCRIPTORS-18.json)',
        'widening': '10% of each bound magnitude outward: low - 0.1 |low|, high + 0.1 |high| (for positive bounds this is the 0.9 x P1 and 1.1 x P99 form the protocol writes for stance time)',
        'percentiles': 'people weighted equally (each person total weight 1); pooled values reported',
        'per_walk': {
            'fixed': gate['per_walk'],
            'no_fall': {'pelvis_fraction_of_standing_height': 0.6, 'min_steady_s': 8.0, 'non_foot_floor_contact': 'none'},
            'speed_m_s': gate['per_walk']['speed_m_s'],
            'cadence_steps_min': gate['per_walk']['cadence_steps_min'],
            'peak_foot_force_bw': gate['per_walk']['peak_foot_force_bw'],
            'stance_time_s': {'low': stance['low_s'], 'high': stance['high_s'],
                              'rule': 'median per-foot stance time and at least 90% of stances within [low, high]'},
            'double_support_fraction_of_stride': gate['per_walk']['double_support_fraction_of_stride'],
            'both_feet_below_20N_fraction_max': gate['per_walk']['both_feet_below_20N_fraction_max'],
            'momentum_closure_max': gate['per_walk']['momentum_closure_max'],
            'tracking_residual_rms_max_bw': gate['per_walk']['tracking_residual_rms_max_bw'],
            'steady_part': 'from 2 s to the end of the 12 s walk (or to a fall)',
            'body_passes': gate['body_passes']},
        'per_generator': {
            'joint_box': {'rows': 'simulated issue rows (task_definition.py, plates 1-4) of passing walks with 200 ms history mean >= 20 N and a defined 100 ms impulse',
                          'features': box, 'min_share_inside_jointly': 0.5,
                          'heel_feature': 'not used: walking-scale admits no marker inputs',
                          'measured_rows': int(len(X)), 'measured_share_inside_jointly_pooled': float(inside.mean()),
                          'measured_share_inside_jointly_people_equal': float(np.mean(list(inside_people.values()))),
                          'measured_share_inside_by_person': inside_people},
            'onset_rate_per_traversal': {'rule': 'per plate, the generator mean of confirmed onsets per traversal within [low, high]',
                                         'plates': onset},
            'reported_not_gated': gate['per_generator']['reported_not_gated']},
        'stance_time_source': stance,
        'reported_plates_1_2_box_not_frozen': box12,
        'virtual_lab_parameters': {'plate_offset_sd_pairs_n': {k: len(v) for k, v in pairs.items()},
                                   'source': 'LAB-FACTS.json unloaded stretches (vlab_sensors.noise_pairs)'},
        'go_no_go': gate['go_no_go'],
        'per_walk_counts': per_walk,
    }
    Path(out_p).write_text(json.dumps(out, indent=1) + '\n')
    brief = {'stance_time_s': out['per_walk']['stance_time_s'], 'box': {k: [v['low'], v['high']] for k, v in box.items()},
             'measured_inside': [out['per_generator']['joint_box']['measured_share_inside_jointly_pooled'],
                                 out['per_generator']['joint_box']['measured_share_inside_jointly_people_equal']],
             'onset': {k: [v['low'], v['high']] for k, v in onset.items()},
             'stance': {k: v for k, v in stance.items() if k not in ('definition',)}}
    print(json.dumps(brief, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:5])

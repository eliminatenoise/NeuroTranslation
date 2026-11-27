"""Apply the frozen realism gate (GATE-THRESHOLDS.json, PROTOCOL.md 7.7) to recorded simulated walks. NumPy only
(environment B or T). Simulated values only; the thresholds were derived from the 18 training people beforehand.

per_walk(raw, G): the per-walk numbers and criteria of one walk recorded by the virtual laboratory recorder
  (vlab_record.FloorRecorder or a subclass), steady part from 2 s to the end or to a fall. Definitions follow
  part0a_check.gait_metrics and g1_walk.walk_numbers (per-foot vertical floor force, loaded at 20 N or more, a stance is
  a complete loaded run inside the steady part). If the walk carries a logged root residual (raw['residual_qfrc'],
  generalised force on the free joint: world force, local moment), the vertical impulse closure includes it and the
  tracking-residual criterion (root residual force RMS / BW) applies.
traversal_rows(raw, G, facts, label): the virtual-laboratory traversals of one walk (vlab_sensors: layouts, plate
  forces, crops, plate offset and noise) passed through the section-6 task code; returns the joint-box features of its
  rows and the confirmed onsets per plate of each traversal.
corpus(results, G): the per-generator criteria over the rows and traversals of the passing walks.
"""
import numpy as np

import task_definition as task
import vlab_sensors as vs

G_VLAB = 9.81
H = 0.001
WARMUP_S = 2.0
LOADED_N = 20.0
FALL_PELVIS_FRACTION = 0.6


def segments(mask):
    mm = np.concatenate(([False], mask, [False]))
    dd = np.diff(mm.astype(np.int8))
    return list(zip(np.flatnonzero(dd == 1), np.flatnonzero(dd == -1)))


def per_walk(raw, G):
    pw = G['per_walk']
    mass = float(raw['mass_kg'])
    bw = mass * G_VLAB
    foot = raw['foot_fz_pre']
    n = len(foot)
    i0 = int(WARMUP_S / H)
    fell = raw.get('fell_at_s', np.nan)
    out = {'steps': int(n), 'fell_at_s': None if np.isnan(fell) else float(fell)}
    steady_s = max(0.0, (n - i0) * H)
    out['steady_s'] = steady_s
    cp = raw['contacts_pre']
    nonfoot_steady = int(((cp[:, 2] < 0) & (cp[:, 0] >= i0)).sum()) if len(cp) else 0
    pel_z = raw['pelvis_xyz'][:, 2]
    low = bool((pel_z[i0:] < FALL_PELVIS_FRACTION * float(raw['standing_pelvis_z'])).any()) if n > i0 else True
    out['no_fall'] = bool(steady_s >= pw['no_fall']['min_steady_s'] and nonfoot_steady == 0 and not low)
    out['nonfoot_floor_contact_rows_steady'] = nonfoot_steady
    c = {k: False for k in ('no_fall', 'speed', 'cadence', 'peak_force', 'stance_time', 'double_support', 'flight', 'closure', 'tracking_residual')}
    c['no_fall'] = out['no_fall']
    res = raw.get('residual_qfrc')
    if n <= i0 + 1000:
        out['criteria'] = c
        out['failed'] = [k for k, v in c.items() if not v]
        out['note'] = 'walk ended before 3 s: steady-part numbers not computed; every criterion counts as failed'
        out['pass'] = False
        return out
    f = foot[i0:]
    loaded = f >= LOADED_N
    out['flight_fraction'] = float(np.mean(~loaded.any(axis=1)))
    peaks, durs, strikes = [], [], []
    for side in range(2):
        for a, b in segments(loaded[:, side]):
            if a == 0 or b == len(f):
                continue
            peaks.append(f[a:b, side].max() / bw)
            durs.append((b - a) * H)
            strikes.append((a, side))
    strikes.sort()
    out['full_stances'] = len(peaks)
    dur = len(f) * H
    out['cadence_steps_min'] = float(len(strikes) / dur * 60.0)
    pr = raw['pelvis_xyz'][i0:, :2]
    fwd = np.asarray(raw['forward_dir'], float)
    out['speed_m_s'] = float((pr[-1] - pr[0]) @ fwd / dur)
    ds = []
    for side in range(2):
        st = [a for a, s_ in strikes if s_ == side]
        for a, b in zip(st[:-1], st[1:]):
            ds.append(float(np.mean(loaded[a:b].all(axis=1))))
    out['double_support_median'] = float(np.median(ds)) if ds else None
    if peaks:
        out['stance_peak_bw'] = {'median': float(np.median(peaks)), 'p99': float(np.percentile(peaks, 99)), 'max': float(np.max(peaks))}
        out['stance_time_s'] = {'median': float(np.median(durs)), 'p01': float(np.percentile(durs, 1)), 'p99': float(np.percentile(durs, 99))}
    total_fz = foot.sum(axis=1) + raw['nonfoot_fz_pre']
    res_fz = np.zeros(n) if res is None else res[:n, 2]
    pz = np.append(raw['pz_pre'], raw['pz_end'])
    gap = np.diff(pz) - (total_fz + res_fz - bw) * H
    out['closure_whole'] = float(abs(gap.sum()) / (bw * n * H))
    out['closure_steady'] = float(abs(gap[i0:].sum()) / (bw * (n - i0) * H))
    if res is not None:
        F = res[i0:n, :3]
        out['residual_force_rms_bw'] = float(np.sqrt(np.mean(np.sum(F ** 2, axis=1))) / bw)
        out['residual_vertical_rms_bw'] = float(np.sqrt(np.mean(F[:, 2] ** 2)) / bw)
        out['residual_vertical_mean_bw'] = float(np.mean(F[:, 2]) / bw)
        out['residual_moment_rms_n_m'] = float(np.sqrt(np.mean(np.sum(res[i0:n, 3:6] ** 2, axis=1))))
        out['residual_vertical_share_of_support'] = float(np.sum(F[:, 2]) / max(1e-9, np.sum(total_fz[i0:] + F[:, 2])))
    c['speed'] = pw['speed_m_s'][0] <= out['speed_m_s'] <= pw['speed_m_s'][1]
    c['cadence'] = pw['cadence_steps_min'][0] <= out['cadence_steps_min'] <= pw['cadence_steps_min'][1]
    pk = pw['peak_foot_force_bw']
    c['peak_force'] = bool(peaks) and pk['median'][0] <= out['stance_peak_bw']['median'] <= pk['median'][1] and out['stance_peak_bw']['p99'] <= pk['p99_max']
    lo, hi = pw['stance_time_s']['low'], pw['stance_time_s']['high']
    c['stance_time'] = bool(durs) and lo <= float(np.median(durs)) <= hi and float(np.mean([lo <= t <= hi for t in durs])) >= 0.9
    dsr = pw['double_support_fraction_of_stride']
    c['double_support'] = out['double_support_median'] is not None and dsr[0] <= out['double_support_median'] <= dsr[1]
    c['flight'] = out['flight_fraction'] < pw['both_feet_below_20N_fraction_max']
    c['closure'] = out['closure_steady'] < pw['momentum_closure_max'] and out['closure_whole'] < pw['momentum_closure_max']
    c['tracking_residual'] = True if res is None else out['residual_force_rms_bw'] <= pw['tracking_residual_rms_max_bw']
    out['criteria'] = {k: bool(v) for k, v in c.items()}
    out['failed'] = [k for k, v in c.items() if not v]
    out['pass'] = bool(all(c.values()))
    return out


def lab_inputs(facts):
    sf = facts['summary']
    y_line = {1: sf['sacrum_y_over_plates_mm']['plus_x']['mean'], -1: sf['sacrum_y_over_plates_mm']['minus_x']['mean']}
    return sf['share_walking_plus_x'], y_line, vs.noise_pairs(facts)


def traversal_rows(raw, facts, label):
    """Traversals of one recorded walk through the virtual laboratory and the section-6 task code."""
    share, y_line, pairs = lab_inputs(facts)
    rng = vs.seeded_rng(f'physics-source-vlab-v1|{label}')
    n = len(raw['foot_fz_pre'])
    layouts, centres, _ = vs.build_layouts(raw['pelvis_xyz'][:, :2], rng, share, y_line)
    plates = vs.plate_signals(raw['contacts_pre'], layouts, n)
    crops = vs.crops(centres, n, rng)
    bw = float(raw['mass_kg']) * G_VLAB
    feats, onsets, travs = [], [], []
    for c in crops:
        if not c['inside_steady_walk']:
            continue
        j, a, L = c['layout'], c['start_step'], c['samples']
        noisy, drawn = vs.add_plate_noise(plates[j, a:a + L], pairs, rng)
        rows = task.walk_rows(noisy)
        hist = rows['force_bins_n'].mean(axis=1)
        sel = rows['inputs_ok'] & (hist >= LOADED_N) & np.isfinite(rows['impulse_ns'])
        feats.append(np.column_stack([hist[sel] / bw, rows['force_bins_n'][sel].max(axis=1) / bw, rows['impulse_ns'][sel] / bw]))
        _, ons = task.plate_states(noisy, np.isfinite(noisy))
        onsets.append([int(len(o)) for o in ons])
        travs.append({'layout': j, 'start_step': a, 'samples': L, 'onsets_per_plate': onsets[-1], 'box_rows': int(sel.sum()),
                      'noise_offset_sd_n': drawn})
    X = np.vstack(feats) if feats else np.zeros((0, 3))
    return X, np.asarray(onsets, dtype=float).reshape(-1, 4), travs


def box_inside(X, G):
    feats = G['per_generator']['joint_box']['features']
    names = ['mean_200ms_force_over_bw', 'largest_20ms_bin_over_bw', 'impulse_100ms_over_bw']
    lo = np.array([feats[k]['low'] for k in names])
    hi = np.array([feats[k]['high'] for k in names])
    return np.all((X >= lo) & (X <= hi), axis=1)


def corpus(X_list, onset_list, G):
    """Per-generator criteria over the rows and traversals of passing walks."""
    if not X_list or sum(len(x) for x in X_list) == 0:
        return {'rows': 0, 'traversals': 0, 'joint_box_share': None, 'onset_rate_per_plate': None,
                'criteria': {'joint_box': False, 'onset_rate': False}, 'pass': False}
    X = np.vstack(X_list)
    O = np.vstack([o for o in onset_list if len(o)])
    share = float(box_inside(X, G).mean())
    rates = O.mean(axis=0)
    pl = G['per_generator']['onset_rate_per_traversal']['plates']
    ok_rate = {str(k + 1): bool(pl[str(k + 1)]['low'] <= rates[k] <= pl[str(k + 1)]['high']) for k in range(4)}
    crit = {'joint_box': share >= G['per_generator']['joint_box']['min_share_inside_jointly'], 'onset_rate': all(ok_rate.values())}
    return {'rows': int(len(X)), 'traversals': int(len(O)), 'joint_box_share': share,
            'onset_rate_per_plate': rates.tolist(), 'onset_rate_ok_per_plate': ok_rate,
            'feature_quantiles': {'p05': np.percentile(X, 5, axis=0).tolist(), 'median': np.median(X, axis=0).tolist(),
                                  'p95': np.percentile(X, 95, axis=0).tolist()},
            'criteria': crit, 'pass': bool(all(crit.values()))}

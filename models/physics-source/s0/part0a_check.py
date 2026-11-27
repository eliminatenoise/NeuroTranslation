"""S0 part 0a: virtual Van Criekinge laboratory on one 20 s walk of the published MyoLeg walking policy.

Builds the four plates at the measured corners, turns the recorded contacts into plate forces and traversal crops,
adds plate noise and simulated markers, passes every traversal through the measured task's input/label code
(task_definition.py, the protocol's own definition; the walking-scale adapter is not committed yet), checks the same
code on the 54 measured walks of the 18 training people, cross-checks both against the earlier Van Criekinge adapter,
and runs the mechanics checks (impulse closure, no non-foot floor load, no external force) and the one-tick
future-replacement test. Environment T, single thread.

Usage: python -I part0a_check.py <RAW.npz> <META.json> <LAB-FACTS.json> <BODY-DESCRIPTORS-18.json> <PROTOCOL.json>
                                 <earlier adapter copy> <out report json> <out traversals npz>"""
import hashlib, importlib.util, json, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import task_definition as task
import vlab_sensors as vs
import vc_read

G = 9.81
H = 0.001


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def welch_psd(x, fs=100.0, nseg=128):          # same estimator as lab_facts.py
    x = x - np.polyval(np.polyfit(np.arange(len(x)), x, 2), np.arange(len(x)))
    win = np.hanning(nseg)
    segs = [x[s:s + nseg] * win for s in range(0, len(x) - nseg + 1, nseg // 2)]
    if not segs:
        return None
    P = np.mean([np.abs(np.fft.rfft(s)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(nseg, 1 / fs), P


def minus60_freq(series_list):
    P = np.mean([s / s.sum() for s in series_list], axis=0)
    db = 10 * np.log10(P / P.max())
    f = np.fft.rfftfreq(128, 1 / 100.0)
    return float(f[np.argmax(db < -60)]) if (db < -60).any() else None


def segments(mask):
    m = np.concatenate(([False], mask, [False]))
    d = np.diff(m.astype(np.int8))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def load_earlier(path):
    spec = importlib.util.spec_from_file_location('earlier_vc_adapter', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def earlier_rows(adapter, force):
    n = len(force)
    iss = adapter.issue_features(np.zeros((n, 14)), force)
    tg = adapter.label_issues(force, iss.ticks)
    return iss, tg


def compare_with_earlier(adapter, force):
    mine_x = task.issue_inputs(force)
    mine_y = task.issue_targets(force, mine_x['issue_tick'])
    iss, tg = earlier_rows(adapter, force)
    return {'ticks': bool(np.array_equal(mine_x['issue_tick'], iss.ticks)),
            'force_bins': bool(np.array_equal(mine_x['force_bins_n'], iss.past_force_n, equal_nan=True)),
            'inputs_ok': bool(np.array_equal(mine_x['inputs_ok'], iss.past_force_ok)),
            'state_at_issue': bool(np.array_equal(mine_x['state_at_issue'], iss.state_at_issue)),
            'new_load': bool(np.array_equal(mine_y['new_load'], tg.new_load, equal_nan=True)),
            'impulse': bool(np.array_equal(mine_y['impulse_ns'], tg.impulse_ns, equal_nan=True))}


def row_schema(rows):
    return {k: {'dtype': str(v.dtype), 'per_row_shape': list(v.shape[1:])} for k, v in rows.items()}


def row_counts(rows):
    ok = rows['inputs_ok']
    imp = ok & np.isfinite(rows['impulse_ns'])
    lab = ok & np.isfinite(rows['new_load'])
    return {'rows': int(len(ok)), 'inputs_ok': int(ok.sum()), 'impulse_eligible': int(imp.sum()),
            'label_known': int(lab.sum()), 'label_positive': int(np.nansum(rows['new_load'][lab])),
            'state_counts_at_issue': {task.STATE_NAMES[s]: int((rows['state_at_issue'] == s).sum()) for s in range(4)}}


def gait_metrics(foot, pelvis, bw, i0):
    """Descriptive gait metrics of a simulated walk from per-foot vertical force at 1 kHz (steady part from i0)."""
    f = foot[i0:]
    loaded = f >= 20.0
    out = {'flight_fraction_both_below_20N': float(np.mean(~loaded.any(axis=1))),
           'both_loaded_fraction': float(np.mean(loaded.all(axis=1)))}
    peaks, durs, strikes = [], [], []
    for side in range(2):
        for a, b in segments(loaded[:, side]):
            if a == 0 or b == len(f):
                continue
            peaks.append(f[a:b, side].max() / bw)
            durs.append((b - a) / 1000.0)
            strikes.append((a, side))
    strikes.sort()
    out['full_stances'] = len(peaks)
    if peaks:
        out['stance_peak_over_bw'] = {'median': float(np.median(peaks)), 'p99': float(np.percentile(peaks, 99)), 'max': float(np.max(peaks))}
        out['stance_time_s'] = {'median': float(np.median(durs)), 'min': float(np.min(durs)), 'max': float(np.max(durs))}
    dur = len(f) / 1000.0
    out['cadence_steps_per_min'] = float(len(strikes) / dur * 60.0)
    pr = pelvis[i0:, :2]
    out['mean_forward_speed_m_s'] = float(np.linalg.norm(pr[-1] - pr[0]) / dur)
    ds = []
    for side in range(2):
        st = [a for a, s in strikes if s == side]
        for a, b in zip(st[:-1], st[1:]):
            ds.append(float(np.mean(loaded[a:b].all(axis=1))))
    if ds:
        out['double_support_fraction_of_stride_median'] = float(np.median(ds))
    return out


def main():
    raw_p, meta_p, facts_p, body_p, proto_p, earlier_p, out_p, trav_p = map(Path, sys.argv[1:9])
    t0 = time.perf_counter()
    z = dict(np.load(raw_p))
    meta = json.loads(meta_p.read_text())
    assert meta['raw_sha256'] == sha(raw_p)
    facts = json.loads(facts_p.read_text())
    body = json.loads(body_p.read_text())
    proto = json.loads(proto_p.read_bytes())
    earlier = load_earlier(earlier_p)
    report = {'schema': 'physics-source-s0-part0a', 'scope': 'simulation and the 18 training people only; no test-group or reserved byte opened',
              'inputs_sha256': {'RAW.npz': sha(raw_p), 'META.json': sha(meta_p), 'LAB-FACTS.json': sha(facts_p),
                                'BODY-DESCRIPTORS-18.json': sha(body_p), 'PROTOCOL.json': sha(proto_p), 'earlier_vc_adapter.py': sha(earlier_p)},
              'code_sha256': {f: sha(HERE / f) for f in ('part0a_check.py', 'task_definition.py', 'vlab_sensors.py', 'vlab_record.py', 'vc_read.py')}}

    # 1. plates at the measured corners
    pp = proto['data_sources'][0]['plates_mm']
    prot = {int(k): (v['x'][0], v['x'][1], v['y'][0], v['y'][1]) for k, v in pp.items()}
    walks_check = json.loads((HERE / 'logs' / 'WALKS-54-CHECK.json').read_text())
    measured_layouts = [json.loads(s) for s in walks_check['distinct_plate_layouts']]
    report['plates'] = {'corners_mm_used': {k: list(v) for k, v in vs.PLATES_LAB_MM.items()},
                        'equal_to_protocol': all(np.allclose(vs.PLATES_LAB_MM[k], prot[k]) for k in range(1, 5)),
                        'measured_layouts_in_54_walks': len(measured_layouts),
                        'equal_to_measured_corners': len(measured_layouts) == 1 and all(
                            np.allclose(vs.PLATES_LAB_MM[k + 1], measured_layouts[0][k], atol=0.06) for k in range(4))}

    # 2. mechanics checks on the whole walk and on the steady part
    m_kg = float(z['mass_kg'])
    mg = m_kg * G
    foot = z['foot_fz_pre']
    total_fz = foot.sum(axis=1)                                   # non-foot floor force is checked to be zero below
    pz = np.append(z['pz_pre'], z['pz_end'])
    n = len(total_fz)
    net_imp = (total_fz - mg) * H
    gap_steps = np.diff(pz) - net_imp
    T = n * H
    i0 = int(vs.WARMUP_S * 1000)
    win = 100
    wgap = np.add.reduceat(gap_steps, np.arange(0, n, win))
    contacts = z['contacts_pre']
    nonfoot_rows = contacts[contacts[:, 2] < 0]
    report['mechanics'] = {
        'impulse_closure_whole_walk': float(abs(gap_steps.sum()) / (mg * T)),
        'impulse_closure_steady_part': float(abs(gap_steps[i0:].sum()) / (mg * (n - i0) * H)),
        'impulse_closure_worst_100ms_window': float(np.max(np.abs(wgap)) / (mg * win * H)),
        'mean_floor_force_over_body_weight_steady_part': float(total_fz[i0:].mean() / mg),
        'threshold': 0.005,
        'non_foot_floor_contacts': int(len(nonfoot_rows)), 'non_foot_floor_force_peak_n': float(z['nonfoot_fz_pre'].max()),
        'contacts_with_other_world_geoms': int(z['other_world_contacts'].sum()),
        'applied_body_force_steps': int(z['xfrc_any'].sum()), 'applied_joint_force_steps': int(z['qfrc_any'].sum()),
        'equality_constraints_to_world': int(len(z['eq_to_world'])), 'mocap_bodies': int(z['nmocap']),
        'tracking_residual': 'none (policy-driven walk; no residual actuator)',
        'pre_vs_post_step_sampling_bit_equal': bool(np.array_equal(z['contacts_pre'], z['contacts_post']) and np.array_equal(z['pz_pre'], z['pz_post'])),
        'force_fixture': meta['force_fixture']}
    mech = report['mechanics']
    mech['passed'] = bool(mech['impulse_closure_whole_walk'] < 0.005 and mech['impulse_closure_steady_part'] < 0.005
                          and mech['non_foot_floor_contacts'] == 0 and mech['contacts_with_other_world_geoms'] == 0
                          and mech['applied_body_force_steps'] == 0 and mech['applied_joint_force_steps'] == 0
                          and mech['equality_constraints_to_world'] == 0 and mech['mocap_bodies'] == 0)

    # 3. layouts, plate forces, traversal crops, noise and markers
    rng = vs.seeded_rng('physics-source-vlab-v1|policy-walk-20s|seed0')
    sfacts = facts['summary']
    y_line = {1: sfacts['sacrum_y_over_plates_mm']['plus_x']['mean'], -1: sfacts['sacrum_y_over_plates_mm']['minus_x']['mean']}
    layouts, centres, arc = vs.build_layouts(z['pelvis_xyz'][:, :2], rng, sfacts['share_walking_plus_x'], y_line)
    plates = vs.plate_signals(contacts, layouts, n)
    on_plates = plates.sum(axis=(0, 2))
    crop = vs.crops(centres, n, rng)
    pairs = vs.noise_pairs(facts)
    marker_world = {k[7:11]: z[k] for k in z if k.startswith('marker_') and k.endswith('_world_m')}
    report['virtual_lab'] = {
        'path_length_m': float(arc[-1]), 'steady_part_from_s': vs.WARMUP_S, 'layout_spacing_m': vs.SPACING_M,
        'along_jitter_m': vs.ALONG_JITTER_M, 'across_jitter_m': vs.ACROSS_JITTER_M,
        'share_walking_plus_x': sfacts['share_walking_plus_x'], 'walking_line_y_mm': {'plus_x': y_line[1], 'minus_x': y_line[-1]},
        'layouts': centres, 'plate_force_never_exceeds_foot_force': bool(np.all(on_plates <= foot.sum(axis=1) + 1e-9)),
        'share_of_steady_foot_load_on_plates': float(on_plates[i0:].sum() / foot[i0:].sum()),
        'noise_pairs_per_plate': {k: int(len(v)) for k, v in pairs.items()}}

    trav_arrays, trav_reports, sim_rows_all = {}, [], []
    marker_psd = {}
    for c in crop:
        j = c['layout']
        rec = {**c, **centres[j]}
        if not c['inside_steady_walk']:
            rec['used'] = False
            trav_reports.append(rec)
            continue
        a, L = c['start_step'], c['samples']
        clean = plates[j, a:a + L]
        noisy, drawn = vs.add_plate_noise(clean, pairs, rng)
        rows = task.walk_rows(noisy)
        sim_rows_all.append(rows)
        cmp = compare_with_earlier(earlier, noisy)
        ntest, nchanged = task.future_replacement_test(noisy, rng)
        gseg = gap_steps[a:a + L]
        loaded_peaks = [float(clean[:, p].max() / mg) for p in range(4) if clean[:, p].max() >= 20.0]
        _, onsets = task.plate_states(noisy, np.isfinite(noisy))
        rec.update({'used': True, 'noise_offset_sd_n': drawn, 'impulse_closure': float(abs(gseg.sum()) / (mg * L * H)),
                    'loaded_plates_clean': [p + 1 for p in range(4) if clean[:, p].max() >= 20.0],
                    'plate_peak_over_bw_clean': loaded_peaks,
                    'confirmed_onsets_per_plate': [int(len(o)) for o in onsets],
                    'rows': row_counts(rows), 'equal_to_earlier_adapter': cmp,
                    'future_replacement': {'issues_tested': ntest, 'issues_changed': nchanged}})
        trav_arrays[f't{j:02d}_force_clean_n'] = clean.astype(np.float32)
        trav_arrays[f't{j:02d}_force_n'] = noisy
        trav_reports.append(rec)
    used = [r for r in trav_reports if r['used']]

    # markers: provisional cutoff chosen so the simulated spectra's -60 dB point matches the training people's
    meas = {k: v['first_freq_below_minus60db_hz'] for k, v in sfacts['marker_spectra'].items()}
    cand = {}
    for fc in np.arange(3.0, 12.5, 0.5):
        r2 = vs.seeded_rng(f'physics-source-vlab-v1|policy-walk-20s|markers|{fc}')
        series = {}
        for rr in used:
            mk, _ = vs.markers_lab(marker_world, z['marker_step'], layouts[rr['layout']], rr['start_step'], rr['samples'], r2, fc)
            for name, arr in mk.items():
                for ax in (0, 2):
                    res = welch_psd(arr[:, ax])
                    if res is not None:
                        series.setdefault(f'{name[1:]}_{"xz"[ax // 2]}', []).append(res[1])
        sim60 = {k: minus60_freq(v) for k, v in series.items()}
        cand[float(fc)] = {'sim_minus60db_hz': sim60, 'mean_abs_diff_hz': float(np.mean([abs(sim60[k] - meas[k]) for k in meas if sim60.get(k) is not None]))}
    fc_best = min(cand, key=lambda k: (cand[k]['mean_abs_diff_hz'], k))
    rm = vs.seeded_rng('physics-source-vlab-v1|policy-walk-20s|markers-final')
    heights = {k: [] for k in ('LHEE', 'RHEE', 'LTOE', 'RTOE')}
    for rr in used:
        mk, sdm = vs.markers_lab(marker_world, z['marker_step'], layouts[rr['layout']], rr['start_step'], rr['samples'], rm, fc_best)
        rr['marker_noise_sd_mm'] = sdm
        for name, arr in mk.items():
            trav_arrays[f't{rr["layout"]:02d}_marker_{name}_mm'] = arr
            heights[name].append(float(np.percentile(arr[:, 2], 5)))
    report['markers'] = {'sites': {k: {'body': b, 'offset_m': list(o)} for k, (b, o) in vs.MARKER_SITES.items()},
                         'rate_hz': 100, 'noise_sd_mm_range': [1.0, 2.0], 'filter': 'Butterworth order 2, forward-backward (zero lag)',
                         'cutoff_hz_provisional': fc_best, 'cutoff_rule': 'cutoff whose simulated -60 dB spectral point best matches the training people mean (0.5 Hz grid, 3-12 Hz); provisional until the S0 marker-spectrum item (variant K) fixes the rule',
                         'measured_minus60db_hz': meas, 'candidates': cand,
                         'stance_height_p05_mm_sim_median': {k: float(np.median(v)) for k, v in heights.items() if v},
                         'stance_height_p05_mm_measured_median': {k: v['median'] for k, v in sfacts['marker_z_p05_mm'].items()}}
    report['traversals'] = trav_reports

    # 4. the same task code on the 54 measured walks of the training people
    members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
    bw_of = {r['subject_code']: r['body_weight_n'] for r in body['rows']}
    meas_rows, meas_cmp, meas_peaks, meas_onsets = [], [], [], []
    fr_tested = fr_changed = 0
    rfr = vs.seeded_rng('physics-source-vlab-v1|measured-future-replacement')
    for idx, mm in enumerate(members):
        p = vc_read.walk_path(mm['archive_member'])
        assert vc_read.sha256(p) == mm['decoded_sha256']
        f = vc_read.read(p, with_platform_check=False)['force_up_n']
        rows = task.walk_rows(f)
        meas_rows.append(rows)
        meas_cmp.append(compare_with_earlier(earlier, f))
        _, ons = task.plate_states(f, np.isfinite(f))
        meas_onsets.append([len(o) for o in ons])
        bw = bw_of[mm['subject_code']]
        meas_peaks += [float(np.nanmax(f[:, k]) / bw) for k in range(4) if np.nanmax(f[:, k]) >= 50.0]
        if idx % 9 == 0:                                         # six walks, every issue time
            a_, b_ = task.future_replacement_test(f, rfr)
            fr_tested += a_
            fr_changed += b_
    cat = lambda lst: {k: np.concatenate([r[k] for r in lst]) for k in lst[0]}
    M, S = cat(meas_rows), cat(sim_rows_all)
    sch_m, sch_s = row_schema(M), row_schema(S)
    report['task'] = {
        'definition': 'PROTOCOL.md section 6 as written (task_definition.py); the walking-scale adapter is not committed, so this check must be repeated at binding with the committed adapter imported by sha256',
        'units': {'force_bins_n': 'N (upward vertical force, 20 ms means)', 'impulse_ns': 'N*s', 'new_load': 'probability target 0/1, NaN unknown',
                  'issue_tick': 'native 1 kHz sample index within the walk or traversal', 'plate': '1-4'},
        'row_schema_measured': sch_m, 'row_schema_simulated': sch_s, 'schemas_equal': sch_m == sch_s,
        'measured': {'people': len({mm['subject_code'] for mm in members}), 'walks': len(members), **row_counts(M)},
        'simulated': {'bodies': 1, 'walks': 1, 'traversals': len(used), **row_counts(S)},
        'equal_to_earlier_adapter': {'measured_walks_all_equal': all(all(c.values()) for c in meas_cmp),
                                     'simulated_traversals_all_equal': all(all(r['equal_to_earlier_adapter'].values()) for r in used)},
        'future_replacement': {'simulated': {'issues_tested': sum(r['future_replacement']['issues_tested'] for r in used),
                                             'issues_changed': sum(r['future_replacement']['issues_changed'] for r in used)},
                               'measured_six_walks': {'issues_tested': fr_tested, 'issues_changed': fr_changed}}}
    imp_m = M['impulse_ns'][M['inputs_ok'] & np.isfinite(M['impulse_ns'])]
    imp_s = S['impulse_ns'][S['inputs_ok'] & np.isfinite(S['impulse_ns'])]
    q = lambda v: {'p05': float(np.percentile(v, 5)), 'median': float(np.median(v)), 'p95': float(np.percentile(v, 95)), 'max': float(np.max(v))}
    sim_peaks = [x for r in used for x in r['plate_peak_over_bw_clean']]
    report['descriptive'] = {
        'note': 'descriptive only; the realism gate thresholds are frozen later in S0 (GATE-THRESHOLDS.json)',
        'impulse_ns_measured': q(imp_m), 'impulse_ns_simulated': q(imp_s),
        'loaded_plate_peak_over_bw_measured': q(np.array(meas_peaks)), 'loaded_plate_peak_over_bw_simulated': q(np.array(sim_peaks)) if sim_peaks else None,
        'confirmed_onsets_per_walk_per_plate_measured_mean': np.mean(meas_onsets, axis=0).tolist(),
        'confirmed_onsets_per_traversal_per_plate_simulated_mean': np.mean([r['confirmed_onsets_per_plate'] for r in used], axis=0).tolist(),
        'policy_walk_gait': gait_metrics(foot, z['pelvis_xyz'], mg, i0)}
    report['walk'] = {k: meta[k] for k in ('what', 'source_tag', 'licence_class', 'env_id', 'seed', 'control_steps_done', 'physics_steps',
                                            'fell_terminated', 'sim_time_s', 'compiled_model_sha256', 'policy_checkpoint_sha256', 'mass_kg', 'wall_s')}
    report['wall_s'] = round(time.perf_counter() - t0, 1)
    np.savez_compressed(trav_p, **trav_arrays)
    report['traversals_npz_sha256'] = sha(trav_p)
    out_p.write_text(json.dumps(report, indent=1) + '\n')
    brief = {k: report[k] for k in ('plates', 'mechanics')}
    brief['task'] = {k: report['task'][k] for k in ('schemas_equal', 'measured', 'simulated', 'equal_to_earlier_adapter', 'future_replacement')}
    brief['descriptive'] = report['descriptive']
    brief['markers_cutoff'] = report['markers']['cutoff_hz_provisional']
    print(json.dumps(brief, indent=1))


if __name__ == '__main__':
    main()

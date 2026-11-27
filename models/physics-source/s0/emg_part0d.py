"""S0 part 0d: checks of the clean-room EMG generator CR-EMG (cr_emg.py), environment T. Simulation and training-people
amplitude reference only.

Subcommands (python -I emg_part0d.py <command> ...):
  units <out.json>
      single-pool checks: action-potential shape and support, recruitment thresholds and range, firing-rate range,
      discharge variability, rate at full excitation.
  walk <RAW.npz> <actuators.json> <ALLOCATION.json> <body_id> <seconds> <out.npz>
      uncalibrated CR-EMG of the published-policy walk excitations (nominal-body walk of part 0a) with the electrode,
      fat and motor-unit parameters of one table body; writes the raw channels and their parameters.
  replace <RAW.npz> <actuators.json> <cut_ms> <variant> <seconds> <out.json>
      one-tick future-replacement test: excitations of every control step starting after cut_ms are replaced
      (variant zeros, ones or random); every channel must be bit-equal at samples 0..cut_ms, before and after a
      fixed amplitude map, and must differ somewhere after the cut.
  summary <EMG-REFERENCE.npz> <EMG-REFERENCE.json> <demo dir> <replace dir> <units.json> <RAW.npz> <actuators.json> <out.json> <maps.npz>
      fits the amplitude maps on the pooled demo bodies, compares mapped and measured RMS-per-bin distributions,
      spectra and between-body spread, the excitation-to-EMG and EMG-to-activation lags, and collects every check.

The policy's excitations are those of a nominal-body walk; giving them other bodies' EMG parameters tests the EMG
generator only, not those bodies' gait.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cr_emg  # noqa: E402

ALLOCATION_SHA256 = '295b01b51bf3dcad7eafe0dbf52dc11814e5bcc90499597994aa14d2c7594d21'
POLICY_RAW_SHA256 = '50a32686bac3d33018e77ecf6140e039a18d6a4b0537ed6a7f5969d8adb13343'
NOMINAL = {'mass_kg': 75.22268733494505, 'stature_m': 1.70}
DT = 0.01
WARMUP_MS = 2000


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sha_arrays(d):
    h = hashlib.sha256()
    for k in sorted(d):
        h.update(k.encode())
        h.update(np.ascontiguousarray(d[k], np.float64).tobytes())
    return h.hexdigest()


def policy_excitation(raw_p, act_p, seconds):
    assert sha_file(raw_p) == POLICY_RAW_SHA256
    a = np.load(raw_p)['actions'].astype(np.float64)
    names = json.loads(Path(act_p).read_text())
    k = int(round(seconds / DT))
    assert a.shape == (2000, 80) and len(names) == 80 and k <= 2000
    return np.clip(a[:k], 0.0, 1.0), names


# ---------------------------------------------------------------- units
def cmd_units(out_p):
    p = cr_emg.PARAMS
    res = {}
    # 1. shapes and support
    x = np.linspace(-6, 6, 120001)
    h1 = np.abs(2 * x * np.exp(-x * x)).max() / cr_emg._HR1_PEAK
    h2 = np.abs((4 * x * x - 2) * np.exp(-x * x)).max() / cr_emg._HR2_PEAK
    pool = cr_emg.make_pool('UNIT', 'Voltage.LTA', 'tibant_l', 0.005)
    fs = p['sim_rate_hz']
    n = 4000
    support = []
    for i in (0, 59, 119):
        t0 = 0.0123456
        w = cr_emg.synthesize(pool, np.array([t0]), np.array([i]), n)
        nz = np.nonzero(w)[0]
        start = t0 + p['nmj_delay_s']
        end = start + 2 * p['support_lambdas'] * pool['lambda_s'][i] + pool['tau_s'][i]
        support.append({'unit': i, 'first_nonzero_s': float(nz[0] / fs), 'start_s': start,
                        'last_nonzero_s': float(nz[-1] / fs), 'end_s': float(end),
                        'zero_before_start': bool(nz[0] / fs >= start), 'zero_after_end': bool(nz[-1] / fs <= end),
                        'sum_over_peak': float(abs(w.sum()) / np.abs(w).max()),
                        'edge_over_peak': float(max(abs(w[nz[0]]), abs(w[nz[-1]])) / np.abs(w).max()),
                        'lambda_ms': float(pool['lambda_s'][i] * 1e3), 'tau_ms': float(pool['tau_s'][i] * 1e3),
                        'depth_mm': float(pool['depth_m'][i] * 1e3)})
    res['shapes'] = {'hr1_peak_after_scaling': float(h1), 'hr2_peak_after_scaling': float(h2), 'single_potentials': support,
                     'pass': bool(abs(h1 - 1) < 1e-6 and abs(h2 - 1) < 1e-6 and all(s['zero_before_start'] and s['zero_after_end'] for s in support))}
    # 2. recruitment on a slow ramp
    k = 4000
    u = np.linspace(0, 1, k, endpoint=False)
    t, i = cr_emg.discharge_times(pool, u, DT, ('units', 'ramp'))
    first = np.array([t[i == j].min() if np.any(i == j) else np.nan for j in range(pool['n'])])
    u_first = np.floor(first / DT) / k
    u_thr = pool['rte'] / pool['e_max']
    step = 1.0 / k
    # a unit can fire only once u >= its threshold; its first discharge falls inside the control step of recruitment
    lead = u_first - u_thr
    res['recruitment'] = {'recruitment_range_drawn': pool['recruitment_range'],
                          'threshold_ratio_last_first': float(pool['rte'][-1] / pool['rte'][0]),
                          'first_unit_threshold_excitation': float(u_thr[0]), 'last_unit_threshold_excitation': float(u_thr[-1]),
                          'units_recruited': int(np.isfinite(first).sum()),
                          'first_discharge_never_before_threshold': bool(np.all(lead >= -1e-12)),
                          'max_excitation_lag_after_threshold': float(np.nanmax(lead)),
                          'max_lag_bound': float(step),
                          'recruitment_order_kept': bool(np.all(np.diff(u_thr) > 0))}
    res['recruitment']['pass'] = bool(res['recruitment']['units_recruited'] == pool['n'] and res['recruitment']['first_discharge_never_before_threshold']
                                      and res['recruitment']['max_excitation_lag_after_threshold'] <= res['recruitment']['max_lag_bound'])
    # 3. firing rates: deterministic rate range over all excitations, mean rates at u = 1 and u = 0.5
    _, fr = cr_emg.firing_rates(pool, np.linspace(0, 1, 2001))
    pos = fr[fr > 0]
    res['rate_range_hz'] = {'min': float(pos.min()), 'max': float(pos.max()), 'pass': bool(pos.min() >= 8 - 1e-9 and pos.max() <= 35 + 1e-9)}
    out = {}
    for level in (1.0, 0.5):
        k = 6000
        t, i = cr_emg.discharge_times(pool, np.full(k, level), DT, ('units', f'const{level}'))
        rates, cvs, target = [], [], []
        _, frl = cr_emg.firing_rates(pool, np.array([level]))
        for j in range(pool['n']):
            tj = np.sort(t[i == j])
            if tj.size > 20:
                isi = np.diff(tj)[1:]
                rates.append(1 / isi.mean())
                cvs.append(isi.std(ddof=1) / isi.mean())
                target.append(frl[j, 0])
        rates, cvs, target = np.array(rates), np.array(cvs), np.array(target)
        out[f'u={level}'] = {'units_active': int(rates.size), 'mean_rate_over_target': {'median': float(np.median(rates / target)), 'min': float((rates / target).min()), 'max': float((rates / target).max())},
                            'isi_cv_drawn': pool['isi_cv'], 'isi_cv_realised': {'median': float(np.median(cvs)), 'p05': float(np.quantile(cvs, .05)), 'p95': float(np.quantile(cvs, .95))}}
    res['discharge_statistics'] = out
    # 4. several pools: drawn ranges
    rr, cv = [], []
    for b in range(64):
        pl = cr_emg.make_pool(f'B{b:04d}', 'Voltage.RGAS', 'gasmed_r', 0.008)
        rr.append(pl['recruitment_range'])
        cv.append(pl['isi_cv'])
    res['drawn_ranges_64_pools'] = {'recruitment_range': [min(rr), max(rr)], 'isi_cv': [min(cv), max(cv)],
                                    'pass': bool(30 <= min(rr) and max(rr) <= 60 and 0.15 <= min(cv) and max(cv) <= 0.25)}
    fats = [cr_emg.fat_depth_m(m, s)[0] for m, s in ((45, 1.95), (115, 1.5), (75.22, 1.70))]
    res['fat_depth_m_examples'] = {'bmi_11.8': fats[0], 'bmi_51.1': fats[1], 'nominal_bmi_26.0': fats[2]}
    res['pass'] = bool(res['shapes']['pass'] and res['recruitment']['pass'] and res['rate_range_hz']['pass'] and res['drawn_ranges_64_pools']['pass']
                       and all(0.95 <= v['mean_rate_over_target']['median'] <= 1.05 for v in out.values()))
    Path(out_p).write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({'pass': res['pass']}))


# ---------------------------------------------------------------- walk
def cmd_walk(raw_p, act_p, alloc_p, body_id, seconds, out_p):
    u, names = policy_excitation(raw_p, act_p, float(seconds))
    raw = Path(alloc_p).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ALLOCATION_SHA256
    row = {r['body_id']: r for r in json.loads(raw)['bodies']['table']}[body_id]
    c0, w0 = time.process_time(), time.time()
    res = cr_emg.generate_walk(u, names, body_id, 'policy-w0', row['mass_kg'], row['stature_m'])
    cpu, wall = time.process_time() - c0, time.time() - w0
    arrays = {f'raw|{k}': v for k, v in res['raw'].items()}
    meta = {k: v for k, v in res.items() if k != 'raw'}
    meta.update({'cpu_s': cpu, 'wall_s': wall, 'walk_s': float(seconds), 'mass_kg': row['mass_kg'], 'stature_m': row['stature_m'],
                 'raw_sha256': sha_arrays(res['raw']), 'cr_emg_sha256': sha_file(HERE / 'cr_emg.py'),
                 'excitation_source': 'published MyoLeg policy, nominal-body walk of part 0a (RAW.npz actions clipped to [0, 1])',
                 'licence_class': 'clean', 'label': 'simulated EMG, CR-EMG, uncalibrated'})
    np.savez(out_p, meta=json.dumps(meta), **arrays)
    print(json.dumps({'body': body_id, 'cpu_s': round(cpu, 2), 'raw_sha256': meta['raw_sha256']}))


# ---------------------------------------------------------------- replace
FIXED_MAP_TARGET = np.geomspace(1e-3, 1.0, cr_emg.PROBS.size)


def cmd_replace(raw_p, act_p, cut_ms, variant, seconds, out_p):
    u, names = policy_excitation(raw_p, act_p, float(seconds))
    cut = int(cut_ms)
    k_first_changed = cut // 10 + 1          # control step k starts at 10 k ms; steps starting after cut_ms change
    v = u.copy()
    if variant == 'zeros':
        v[k_first_changed:] = 0.0
    elif variant == 'ones':
        v[k_first_changed:] = 1.0
    elif variant == 'random':
        v[k_first_changed:] = np.random.Generator(np.random.PCG64(cut)).random(v[k_first_changed:].shape)
    else:
        raise ValueError(variant)
    a = cr_emg.generate_walk(u, names, 'B0000', 'policy-w0', NOMINAL['mass_kg'], NOMINAL['stature_m'])
    b = cr_emg.generate_walk(v, names, 'B0000', 'policy-w0', NOMINAL['mass_kg'], NOMINAL['stature_m'])
    rows = {}
    for ch in a['raw']:
        xa, xb = a['raw'][ch], b['raw'][ch]
        amap = cr_emg.fit_amplitude_map(cr_emg.causal_rms(xa)[WARMUP_MS:], FIXED_MAP_TARGET)
        ya, yb = cr_emg.apply_amplitude_map(xa, amap), cr_emg.apply_amplitude_map(xb, amap)
        rows[ch] = {'raw_equal_through_cut': bool(np.array_equal(xa[:cut + 1], xb[:cut + 1])),
                    'mapped_equal_through_cut': bool(np.array_equal(ya[:cut + 1], yb[:cut + 1])),
                    'first_differing_sample': int(np.argmax(xa != xb)) if np.any(xa != xb) else None}
    changed = [r['first_differing_sample'] for r in rows.values() if r['first_differing_sample'] is not None]
    res = {'cut_ms': cut, 'variant': variant, 'first_changed_control_step': k_first_changed,
           'first_changed_control_step_starts_ms': 10 * k_first_changed, 'channels': rows,
           'all_equal_through_cut': bool(all(r['raw_equal_through_cut'] and r['mapped_equal_through_cut'] for r in rows.values())),
           'changed_after_cut': bool(len(changed) > 0 and min(changed) > cut),
           'earliest_change_ms': min(changed) if changed else None}
    Path(out_p).write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({'cut': cut, 'variant': variant, 'equal': res['all_equal_through_cut'], 'changed_after': res['changed_after_cut'], 'earliest': res['earliest_change_ms']}))


# ---------------------------------------------------------------- summary
def quantile_compare(sim_q, meas_q):
    grid = np.unique(np.concatenate([sim_q, meas_q]))
    fs = np.searchsorted(sim_q, grid, side='right') / sim_q.size
    fm = np.searchsorted(meas_q, grid, side='right') / meas_q.size
    return float(np.max(np.abs(fs - fm)))


def median_frequency(x):
    f, pxx = signal.welch(x - x.mean(), fs=1000.0, nperseg=256)
    band = (f >= 20) & (f <= 450)
    c = np.cumsum(pxx[band])
    return float(f[band][np.searchsorted(c, c[-1] / 2)])


def activation(u_1k, dt=0.001, t_act=0.01, t_deact=0.04):
    """MuJoCo muscle activation dynamics (dyntype muscle, no smoothing), forward Euler at 1 ms."""
    a = np.zeros_like(u_1k)
    act = 0.0
    for j, e in enumerate(u_1k):
        tau = t_act * (0.5 + 1.5 * act) if e > act else t_deact / (0.5 + 1.5 * act)
        act = act + dt * (e - act) / tau
        a[j] = act
    return a


def best_lag(x, y, max_lag):
    """Lag (samples) in [-max_lag, max_lag] maximising the correlation of x(t) with y(t + lag)."""
    x = (x - x.mean()) / x.std()
    y = (y - y.mean()) / y.std()
    lags = np.arange(-max_lag, max_lag + 1)
    r = [np.mean(x[max(0, -L):len(x) - max(0, L)] * y[max(0, L):len(y) - max(0, -L)]) for L in lags]
    return int(lags[int(np.argmax(r))]), float(np.max(r))


def cmd_summary(ref_npz, ref_json, demo_dir, rep_dir, units_p, raw_p, act_p, out_p, maps_p):
    ref = np.load(ref_npz)
    refj = json.loads(Path(ref_json).read_text())
    demos = sorted(Path(demo_dir).glob('B*.npz'))
    bodies = []
    raw = {}
    for f in demos:
        z = np.load(f)
        meta = json.loads(str(z['meta']))
        bodies.append(meta)
        for k in z.files:
            if k.startswith('raw|'):
                raw.setdefault(k[4:], {})[meta['body_id']] = z[k]
    channels = sorted(raw)
    maps = {}
    per_channel = {}
    for ch in channels:
        tgt = ref[f'pooled|all18|{ch}']
        envs = [cr_emg.causal_rms(x)[WARMUP_MS:] for x in raw[ch].values()]
        # equal weight per body: same number of samples per body
        amap = cr_emg.fit_amplitude_map(np.concatenate(envs), tgt)
        maps[f'src|{ch}'], maps[f'dst|{ch}'] = amap['src'], amap['dst']
        mapped = {b: cr_emg.apply_amplitude_map(x, amap) for b, x in raw[ch].items()}
        binq = [np.quantile(cr_emg.bin_rms(y[WARMUP_MS:]), cr_emg.PROBS) for y in mapped.values()]
        pooled_sim = np.quantile(np.concatenate(binq), cr_emg.PROBS)
        ks_mapped = quantile_compare(pooled_sim, tgt)
        med_body = np.array([q[500] for q in binq])
        mdf_sim = [median_frequency(y[WARMUP_MS:]) for y in mapped.values()]
        clipped = float(np.mean([np.mean(np.abs(y[WARMUP_MS:]) >= cr_emg.PARAMS['recording_limit_v']) for y in mapped.values()]))
        rj = refj['channels'][ch]
        per_channel[ch] = {
            'bodies': len(mapped),
            'ks_bin_rms_mapped_vs_measured': ks_mapped,
            'quantile_ratio_sim_over_measured': {f'p{int(p * 100):02d}': float(pooled_sim[int(p * 1000)] / tgt[int(p * 1000)]) for p in (0.05, 0.25, 0.5, 0.75, 0.95)},
            'between_body_sd_log_median_bin_rms': float(np.std(np.log(med_body), ddof=1)),
            'measured_between_person_sd_log_median_bin_rms': rj['between_person_sd_of_log_median_bin_rms'],
            'median_frequency_hz_sim': {'median': float(np.median(mdf_sim)), 'range': [float(min(mdf_sim)), float(max(mdf_sim))]},
            'median_frequency_hz_measured': rj['median_frequency_hz'],
            'mapped_samples_at_recording_limit': clipped,
            'fold_target_p50_over_all18_p50': {f'fold{k}': float(ref[f'pooled|fit_fold{k}|{ch}'][500] / tgt[500]) for k in range(4) if f'pooled|fit_fold{k}|{ch}' in ref.files}}
    np.savez(maps_p, **maps)
    # lags on the nominal body (B0000 parameters) for channels with one muscle
    u, names = policy_excitation(raw_p, act_p, 20.0)
    single = {'Voltage.LTA': 'tibant_l', 'Voltage.RTA': 'tibant_r', 'Voltage.LRF': 'recfem_l', 'Voltage.RRF': 'recfem_r',
              'Voltage.LST': 'semiten_l', 'Voltage.RST': 'semiten_r', 'Voltage.LVL': 'vaslat_l', 'Voltage.RVL': 'vaslat_r'}
    lags = {}
    b0 = 'B0000'
    for ch, mus in single.items():
        if ch not in raw or b0 not in raw[ch]:
            continue
        e1k = np.repeat(u[:, names.index(mus)], 10)
        env = cr_emg.causal_rms(raw[ch][b0], 20)
        act = activation(e1k)
        sl = slice(WARMUP_MS, len(env))
        l1, r1 = best_lag(e1k[sl], env[sl], 100)
        l2, r2 = best_lag(env[sl], act[sl], 100)
        lags[ch] = {'excitation_to_emg_envelope_ms': l1, 'corr': r1, 'emg_envelope_to_activation_ms': l2, 'corr_act': r2}
    units = json.loads(Path(units_p).read_text())
    reps = [json.loads(p.read_text()) for p in sorted(Path(rep_dir).glob('*.json'))]
    cpu = np.array([b['cpu_s'] for b in bodies])
    walk_s = np.array([b['walk_s'] for b in bodies])
    per_walk_s = float(np.median(cpu / walk_s))
    res = {
        'schema': 'physics-source-s0-part0d-cr-emg-check',
        'units': units,
        'future_replacement': {'tests': len(reps), 'all_equal_through_cut': bool(all(r['all_equal_through_cut'] for r in reps)),
                               'all_changed_after_cut': bool(all(r['changed_after_cut'] for r in reps)),
                               'cuts_ms': sorted({r['cut_ms'] for r in reps}), 'variants': sorted({r['variant'] for r in reps}),
                               'min_earliest_change_minus_cut_ms': int(min(r['earliest_change_ms'] - r['cut_ms'] for r in reps))},
        'determinism': None,
        'demo_bodies': [b['body_id'] for b in bodies],
        'demo_raw_sha256': {b['body_id']: b['raw_sha256'] for b in bodies},
        'amplitude_map': {'target': 'people-equal RMS per 20 ms bin, all 18 training people (EMG-REFERENCE)', 'fitted_on': 'pooled causal 20-sample RMS of the demo bodies after 2 s, equal samples per body',
                          'channels': per_channel},
        'lags_nominal_body': lags,
        'timing': {'cpu_s_per_walk_second_12_channels_median': per_walk_s, 'cpu_s_per_demo_walk': {'median': float(np.median(cpu)), 'max': float(cpu.max())},
                   'walk_s': float(np.median(walk_s))},
        'masked_channels': sorted(set(sum((b['masked'] for b in bodies), []))),
        'inputs_sha256': {'EMG-REFERENCE.npz': sha_file(ref_npz), 'EMG-REFERENCE.json': sha_file(ref_json), 'policy RAW.npz': sha_file(raw_p),
                          'units.json': sha_file(units_p)},
        'code_sha256': {'cr_emg.py': sha_file(HERE / 'cr_emg.py'), 'emg_part0d.py': sha_file(Path(__file__))},
        'maps_npz_sha256': sha_file(maps_p)}
    Path(out_p).write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({'replace_ok': res['future_replacement']['all_equal_through_cut'], 'ks': {c: round(v['ks_bin_rms_mapped_vs_measured'], 3) for c, v in per_channel.items()}}))


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    {'units': cmd_units, 'walk': cmd_walk, 'replace': cmd_replace, 'summary': cmd_summary}[cmd](*args)

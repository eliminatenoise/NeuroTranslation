"""CR-EMG: a clean-room motor-unit surface EMG generator for simulated walks (physics-source protocol v1, section 7.6).

Clean room. This file was written from published equations only. When it was written, its author had not opened or
read any MyoGen source file, documentation page, docstring or example (record: logs/emg/CR-EMG-CLEAN-ROOM.json).
Licence class: clean (project code). Dependencies: NumPy and SciPy only.

Input: muscle excitations u in [0, 1] (the MuJoCo ctrl of the MyoLeg muscles) at the 10 ms control step, held
constant within each step exactly as MuJoCo applies them. EMG is driven by excitation, so it precedes force, which
follows MuJoCo's muscle activation dynamics.

Model, with sources:
1. Pool and recruitment (Fuglevand, Winter and Patla 1993, J Neurophysiol 70:2470-2488). n = 120 units per muscle.
   Recruitment threshold RTE_i = exp(ln(RR) i / n), i = 1..n, recruitment range RR drawn per body and muscle in
   [30, 60]. Excitation E = u E_max with E_max = RTE_n + (PFR_n - MFR) / g_e, so the last unit reaches its peak rate
   at u = 1.
2. Rate coding (same source). FR_i = g_e (E - RTE_i) + MFR while E >= RTE_i, capped at PFR_i = PFR_1 - PFRD RTE_i / RTE_n,
   with MFR = 8 Hz, PFR_1 = 35 Hz, PFRD = 10 Hz, g_e = 1 Hz per excitation unit. Rates stay within 8 to 35 Hz.
3. Discharge times (same source). The interval after a discharge at t_k is Gaussian with mean 1 / FR_i(t_k) and
   coefficient of variation cv, drawn per body and muscle in [0.15, 0.25], truncated at 3 SD by redrawing. A unit
   stops when E falls below its threshold. On (re)recruitment its first discharge falls at a uniformly random time
   within the 10 ms control step in which it is recruited, and not earlier than 1 / PFR_i after its last discharge.
   This is a choice of this implementation: the excitation is known only per control step, so the threshold crossing
   time inside the step is unknown, and units recruited in the same step do not discharge together.
4. Action potential shape: Hermite-Rodriguez functions (Lo Conte, Merletti and Sandri 1994, IEEE Trans Biomed Eng
   41:1147-1159), HR1(x) = 2x exp(-x^2) and HR2(x) = (4x^2 - 2) exp(-x^2), each scaled to unit peak magnitude. The
   monopolar potential of unit i is A_i [(1 - c_i) HR1 + c_i HR2]((t - t_c) / lambda_i), c_i uniform in [0, 1].
5. Volume conductor and electrodes. These are choices of this implementation, stated so that they can be replaced:
   source depth h_i = fat + 1 mm skin + z_i, z_i uniform in [0, 15] mm below the muscle surface; fat depth from body
   mass index, 2 mm at BMI 18 to 15 mm at BMI 34, linear and clipped; amplitude A_i = (RTE_i / RTE_1) exp(-h_i / 10 mm)
   (later-recruited units have larger potentials, and fat attenuates them); time scale
   lambda_i = sqrt(h_i^2 + (6 mm)^2) / v_i; conduction velocity v_i rises linearly with recruitment order from 3.5 to
   5.0 m/s; bipolar (single differential) electrodes 20 mm apart along the fibres: MUAP(t) = V(t) - V(t - d / v_i).
6. Causality. Each potential starts 1 ms after its discharge (t_c = t_k + 1 ms + 3.5 lambda_i) and is exactly zero
   before that and beyond t_c + d / v_i + 3.5 lambda_i. The band-pass filter is causal and the additive noise does not
   depend on the signal. Output sample j (time j ms) therefore depends only on excitations of control steps that start
   at or before j ms.
7. Recording. Units are summed at 10 kHz. White noise is added at a signal-to-noise ratio drawn per body and channel
   in [10, 30] dB, relative to the channel's RMS at constant excitation 0.2 (a 2 s calibration run of the same pools
   with their own random streams, first 0.5 s skipped). The sum is band-passed 20-450 Hz (causal 4th-order
   Butterworth band-pass, second-order sections), decimated to 1 kHz by keeping every tenth sample, and multiplied by
   a log-normal gain per body and channel (log-SD 0.3). This raw output is in arbitrary units and uncalibrated.
8. Amplitude calibration (protocol 7.6: each channel's amplitude is quantile-mapped to the training-people RMS
   distribution). A monotone map m is fitted per channel from the pooled simulated corpus to the people-equal
   distribution of measured RMS per 20 ms bin, and applied causally: y(t) = x(t) m(r(t)) / r(t), where r(t) is the RMS
   of the last 20 samples of x. The result is in volts, clipped at the measured recording range of +-1.25 V, and
   labelled calibrated.

Channels use the Van Criekinge names Voltage.<side><muscle>: BF = bflh + bfsh and GAS = gaslat + gasmed (one pool per
muscle, summed), RF = recfem, ST = semiten, TA = tibant, VL = vaslat. ERS needs torso muscles (G3c, G3f): it is
generated only when a torso-muscle list is given and is masked otherwise.

Random streams are derived from sha256 of the version, a purpose, the body, the walk, the channel and the muscle.
Each unit has its own prefix-stable streams, consumed in time order, so a change of excitation after time t changes no
sample at or before t.
"""
import hashlib

import numpy as np
from scipy import signal

VERSION = 'cr-emg-v1'

PARAMS = {
    'units_per_muscle': 120,
    'recruitment_range': (30.0, 60.0),
    'min_rate_hz': 8.0,
    'peak_rate_first_hz': 35.0,
    'peak_rate_drop_hz': 10.0,
    'rate_gain_hz_per_unit': 1.0,
    'isi_cv': (0.15, 0.25),
    'isi_truncation_sd': 3.0,
    'conduction_velocity_m_s': (3.5, 5.0),
    'electrode_spacing_m': 0.020,
    'skin_m': 0.001,
    'unit_depth_in_muscle_m': (0.0, 0.015),
    'fat_m': (0.002, 0.015),
    'fat_bmi_range': (18.0, 34.0),
    'source_halfwidth_m': 0.006,
    'attenuation_length_m': 0.010,
    'nmj_delay_s': 0.001,
    'support_lambdas': 3.5,
    'sim_rate_hz': 10000,
    'output_rate_hz': 1000,
    'band_hz': (20.0, 450.0),
    'band_order': 4,
    'snr_db': (10.0, 30.0),
    'snr_reference_excitation': 0.2,
    'calibration_s': 2.0,
    'calibration_skip_s': 0.5,
    'gain_log_sd': 0.3,
    'recording_limit_v': 1.25,
    'rms_window_samples': 20,
}

SIDES = {'L': '_l', 'R': '_r'}
CHANNEL_MUSCLES = {'BF': ('bflh', 'bfsh'), 'GAS': ('gaslat', 'gasmed'), 'RF': ('recfem',), 'ST': ('semiten',),
                   'TA': ('tibant',), 'VL': ('vaslat',)}
CHANNELS = tuple(f'Voltage.{s}{m}' for s in ('L', 'R') for m in ('ERS', 'BF', 'GAS', 'RF', 'ST', 'TA', 'VL'))

_HR1_PEAK = np.sqrt(2.0) * np.exp(-0.5)   # max |2x exp(-x^2)|, at x = 1/sqrt(2)
_HR2_PEAK = 2.0                            # max |(4x^2 - 2) exp(-x^2)|, at x = 0
_SOS = None


def _seed(*parts):
    text = '|'.join([VERSION] + [str(p) for p in parts])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:16], 'little')


def _rng(*parts):
    return np.random.Generator(np.random.PCG64(_seed(*parts)))


class _Stream:
    """Prefix-stable stream of draws: blocks of 64 are drawn in order, so the k-th value never depends on how many
    values are used later."""

    def __init__(self, seed_seq, kind):
        self.g = np.random.Generator(np.random.PCG64(seed_seq))
        self.kind = kind
        self.buf = np.empty(0)
        self.pos = 0

    def _next(self):
        if self.pos == self.buf.size:
            self.buf = self.g.standard_normal(64) if self.kind == 'normal' else self.g.random(64)
            self.pos = 0
        v = float(self.buf[self.pos])
        self.pos += 1
        return v

    def uniform(self):
        return self._next()

    def truncated_normal(self, limit):
        while True:
            z = self._next()
            if -limit <= z <= limit:
                return z


def band_sos():
    global _SOS
    if _SOS is None:
        _SOS = signal.butter(PARAMS['band_order'], PARAMS['band_hz'], btype='bandpass', fs=PARAMS['sim_rate_hz'],
                             output='sos')
    return _SOS


def noise_power_gain():
    """Mean of |H|^2 over 0..Nyquist: the output variance of the band-pass for unit-variance white input."""
    _, h = signal.sosfreqz(band_sos(), worN=65536, fs=PARAMS['sim_rate_hz'])
    return float(np.mean(np.abs(h) ** 2))


def fat_depth_m(mass_kg, stature_m):
    bmi = mass_kg / stature_m ** 2
    b0, b1 = PARAMS['fat_bmi_range']
    f0, f1 = PARAMS['fat_m']
    return float(np.clip(f0 + (f1 - f0) * (bmi - b0) / (b1 - b0), f0, f1)), float(bmi)


def make_pool(body_id, channel, muscle, fat_m):
    """Motor-unit pool of one muscle under one electrode. Depends on the body, channel and muscle, not on the walk."""
    p = PARAMS
    g = _rng('pool', body_id, channel, muscle)
    n = p['units_per_muscle']
    rr = float(g.uniform(*p['recruitment_range']))
    isi_cv = float(g.uniform(*p['isi_cv']))
    depth_in_muscle = g.uniform(*p['unit_depth_in_muscle_m'], n)
    mix = g.uniform(0.0, 1.0, n)
    i = np.arange(1, n + 1)
    rte = np.exp(np.log(rr) * i / n)
    pfr = p['peak_rate_first_hz'] - p['peak_rate_drop_hz'] * rte / rte[-1]
    e_max = rte[-1] + (pfr[-1] - p['min_rate_hz']) / p['rate_gain_hz_per_unit']
    v0, v1 = p['conduction_velocity_m_s']
    v = v0 + (v1 - v0) * (i - 1) / (n - 1)
    h = fat_m + p['skin_m'] + depth_in_muscle
    amp = (rte / rte[0]) * np.exp(-h / p['attenuation_length_m'])
    lam = np.sqrt(h ** 2 + p['source_halfwidth_m'] ** 2) / v
    tau = p['electrode_spacing_m'] / v
    return {'body_id': body_id, 'channel': channel, 'muscle': muscle, 'n': n, 'recruitment_range': rr,
            'isi_cv': isi_cv, 'rte': rte, 'peak_rate_hz': pfr, 'e_max': float(e_max), 'depth_m': h, 'mix': mix,
            'conduction_velocity_m_s': v, 'amplitude': amp, 'lambda_s': lam, 'tau_s': tau}


def firing_rates(pool, u):
    """(n, K) rate of each unit in each control step; 0 where not recruited."""
    p = PARAMS
    e = np.asarray(u, np.float64) * pool['e_max']
    rte = pool['rte'][:, None]
    on = e[None, :] >= rte
    fr = np.minimum(p['rate_gain_hz_per_unit'] * (e[None, :] - rte) + p['min_rate_hz'], pool['peak_rate_hz'][:, None])
    return on, np.where(on, fr, 0.0)


def discharge_times(pool, u, dt_ctrl, stream_key):
    """Discharge times (s) and unit indices for excitation u[k], held over [k dt, (k + 1) dt)."""
    k_total = len(u)
    on, fr = firing_rates(pool, u)
    lim = PARAMS['isi_truncation_sd']
    cv = pool['isi_cv']
    children = np.random.SeedSequence(_seed('spikes', *stream_key)).spawn(2 * pool['n'])
    ar = np.arange(k_total + 1)
    min_isi = (1.0 / pool['peak_rate_hz']).tolist()
    times, units = [], []
    for i in range(pool['n']):
        on_i = on[i]
        if not on_i.any():
            continue
        next_on = np.minimum.accumulate(np.where(np.append(on_i, True), ar, k_total)[::-1])[::-1].tolist()
        next_off = np.minimum.accumulate(np.where(np.append(~on_i, True), ar, k_total)[::-1])[::-1].tolist()
        frow = fr[i].tolist()
        zs = _Stream(children[2 * i], 'normal')
        ps = _Stream(children[2 * i + 1], 'uniform')
        out = []
        t_last = -np.inf
        k_on = next_on[0]
        while k_on < k_total:
            t = max((k_on + ps.uniform()) * dt_ctrl, t_last + min_isi[i])
            k_prev = k_on
            while True:
                k = int(t / dt_ctrl)
                if k >= k_total:
                    k_on = k_total
                    break
                k_off = next_off[k_prev + 1]
                if k_off <= k:
                    k_on = next_on[k_off]
                    break
                out.append(t)
                t_last = t
                t = t + (1.0 + cv * zs.truncated_normal(lim)) / frow[k]
                k_prev = k
        if out:
            times.append(np.asarray(out))
            units.append(np.full(len(out), i, np.int64))
    if not times:
        return np.empty(0), np.empty(0, np.int64)
    t_all, i_all = np.concatenate(times), np.concatenate(units)
    # Time order (ties by unit): the discharges up to any time t then form the same prefix whatever happens after t,
    # so synthesize() adds every sample's contributions in the same order and earlier samples stay bit-equal.
    order = np.lexsort((i_all, t_all))
    return t_all[order], i_all[order]


def _hr_mix(x, c):
    g = np.exp(-x * x)
    return ((1.0 - c) * (2.0 * x * g) / _HR1_PEAK + c * ((4.0 * x * x - 2.0) * g) / _HR2_PEAK)


def synthesize(pool, t_spk, i_spk, n_samples, chunk=1024):
    """Sum of bipolar motor-unit action potentials on the 10 kHz grid (sample m at time m / fs)."""
    p = PARAMS
    fs = p['sim_rate_hz']
    out = np.zeros(n_samples)
    if t_spk.size == 0:
        return out
    q = p['support_lambdas']
    lam_all, tau_all = pool['lambda_s'], pool['tau_s']
    length = int(np.ceil((2 * q * lam_all.max() + tau_all.max()) * fs)) + 2
    offs = np.arange(length)
    for a in range(0, t_spk.size, chunk):
        ts, iu = t_spk[a:a + chunk], i_spk[a:a + chunk]
        lam, tau, amp, mix = lam_all[iu][:, None], tau_all[iu][:, None], pool['amplitude'][iu][:, None], pool['mix'][iu][:, None]
        start = (ts + p['nmj_delay_s'])[:, None]
        tc = start + q * lam
        end = tc + tau + q * lam
        m = np.ceil(start * fs).astype(np.int64) + offs[None, :]
        tt = m / fs
        w = amp * (_hr_mix((tt - tc) / lam, mix) - _hr_mix((tt - tc - tau) / lam, mix))
        keep = (tt >= start) & (tt <= end) & (m < n_samples)
        out += np.bincount(m[keep], weights=w[keep], minlength=n_samples)
    return out


def channel_pools(channel, muscle_names, body_id, fat_m, torso_muscles=None):
    """Pools feeding one channel, or None if the channel's muscles are not in the model (masked)."""
    side, name = channel[len('Voltage.')], channel[len('Voltage.') + 1:]
    if name == 'ERS':
        muscles = tuple((torso_muscles or {}).get(side, ()))
    else:
        muscles = tuple(m + SIDES[side] for m in CHANNEL_MUSCLES[name])
    if not muscles or any(m not in muscle_names for m in muscles):
        return None
    return [make_pool(body_id, channel, m, fat_m) for m in muscles]


def _record(pools, u_cols, dt_ctrl, key_prefix, n10):
    s = np.zeros(n10)
    counts = {}
    for pool, u in zip(pools, u_cols):
        t, i = discharge_times(pool, u, dt_ctrl, key_prefix + (pool['muscle'],))
        counts[pool['muscle']] = int(t.size)
        s += synthesize(pool, t, i, n10)
    return s, counts


def generate_walk(excitation, muscle_names, body_id, walk_id, mass_kg, stature_m, dt_ctrl=0.01, channels=CHANNELS,
                  torso_muscles=None):
    """Uncalibrated CR-EMG of one walk at 1 kHz (arbitrary units).

    excitation: (K, M) excitations of the M muscles in muscle_names at the control step dt_ctrl; values outside [0, 1]
    are clipped, as MuJoCo clips ctrl. Returns raw channels, masked channel names and every drawn parameter."""
    p = PARAMS
    x = np.asarray(excitation, np.float64)
    assert x.ndim == 2 and x.shape[1] == len(muscle_names) and np.all(np.isfinite(x))
    clipped = int(np.sum((x < 0) | (x > 1)))
    x = np.clip(x, 0.0, 1.0)
    names = list(muscle_names)
    k_total = x.shape[0]
    ratio = p['sim_rate_hz'] // p['output_rate_hz']
    n10 = int(round(k_total * dt_ctrl * p['sim_rate_hz']))
    fat_m, bmi = fat_depth_m(mass_kg, stature_m)
    sos = band_sos()
    npg = noise_power_gain()
    k_cal = int(round(p['calibration_s'] / dt_ctrl))
    n_cal = int(round(p['calibration_s'] * p['sim_rate_hz']))
    skip_cal = int(round(p['calibration_skip_s'] * p['output_rate_hz']))
    raw, masked, meta = {}, [], {}
    for ch in channels:
        pools = channel_pools(ch, names, body_id, fat_m, torso_muscles)
        if pools is None:
            masked.append(ch)
            continue
        u_cols = [x[:, names.index(pl['muscle'])] for pl in pools]
        cal_u = [np.full(k_cal, p['snr_reference_excitation']) for _ in pools]
        cal, _ = _record(pools, cal_u, dt_ctrl, ('calibration', body_id, ch), n_cal)
        ref_rms = float(np.sqrt(np.mean(signal.sosfilt(sos, cal)[::ratio][skip_cal:] ** 2)))
        g = _rng('channel', body_id, ch)
        snr_db = float(g.uniform(*p['snr_db']))
        gain = float(np.exp(p['gain_log_sd'] * g.standard_normal()))
        sig, counts = _record(pools, u_cols, dt_ctrl, ('walk', body_id, walk_id, ch), n10)
        sigma = ref_rms / 10 ** (snr_db / 20) / np.sqrt(npg)
        noise = sigma * _rng('noise', body_id, walk_id, ch).standard_normal(n10)
        raw[ch] = gain * signal.sosfilt(sos, sig + noise)[::ratio]
        meta[ch] = {'muscles': [pl['muscle'] for pl in pools],
                    'recruitment_range': [pl['recruitment_range'] for pl in pools],
                    'isi_cv': [pl['isi_cv'] for pl in pools], 'discharges': counts, 'snr_db': snr_db, 'gain': gain,
                    'reference_rms': ref_rms, 'noise_sd_10khz': float(sigma)}
    return {'version': VERSION, 'fs_hz': p['output_rate_hz'], 'n_samples': n10 // ratio, 'raw': raw,
            'masked': masked, 'calibrated': False, 'units': 'arbitrary (uncalibrated)', 'body_id': body_id,
            'walk_id': walk_id, 'fat_m': fat_m, 'bmi': bmi, 'excitation_values_clipped': clipped, 'channels': meta}


def causal_rms(x, window=None):
    """RMS of the last `window` samples at every sample (fewer at the start); each value uses only its own past."""
    w = window or PARAMS['rms_window_samples']
    x2 = np.concatenate([np.zeros(w - 1), np.asarray(x, np.float64) ** 2])
    s = np.lib.stride_tricks.sliding_window_view(x2, w).sum(axis=1)
    count = np.minimum(np.arange(1, len(x) + 1), w)
    return np.sqrt(s / count)


def bin_rms(x, start=0, width=20):
    """RMS per non-overlapping bin of `width` samples starting at `start` (the walking-scale EMG feature)."""
    x = np.asarray(x, np.float64)
    n = (len(x) - start) // width
    return np.sqrt(np.mean(x[start:start + n * width].reshape(n, width) ** 2, axis=1))


PROBS = np.linspace(0.0, 1.0, 1001)


def fit_amplitude_map(sim_rms_values, target_quantiles):
    """Monotone map from the pooled simulated RMS distribution to the target RMS quantiles (both on PROBS)."""
    src = np.quantile(np.asarray(sim_rms_values, np.float64), PROBS)
    dst = np.asarray(target_quantiles, np.float64)
    assert dst.shape == PROBS.shape and np.all(np.diff(dst) >= 0) and src[0] > 0 and dst[0] > 0
    src = np.maximum.accumulate(src * (1.0 + 1e-12 * np.arange(src.size)))
    return {'src': src, 'dst': dst}


def apply_amplitude_map(x, amap, limit=True):
    """Causal amplitude map: y(t) = x(t) m(r(t)) / r(t), then the recording range. Calibrated output in volts."""
    r = np.maximum(causal_rms(x), 1e-300)
    m = np.exp(np.interp(np.log(r), np.log(amap['src']), np.log(amap['dst'])))
    y = np.asarray(x, np.float64) * (m / r)
    if limit:
        lim = PARAMS['recording_limit_v']
        y = np.clip(y, -lim, lim)
    return y

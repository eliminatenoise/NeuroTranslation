"""Measured facts of the Van Criekinge laboratory needed by the virtual laboratory, from the 54 walks of the 18
training people only: walking direction and lateral walking line relative to the plates, plate loading order,
plate offset and noise on unloaded stretches, zeroed plate channels, heel/toe marker heights in stance and marker
spectra. Usage: python -I lab_facts.py <PROTOCOL.json> <out json>"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vc_read

UNLOADED_ABS_N = 50.0     # candidate unloaded samples
GUARD = 150               # samples (ms) kept clear of any |F| >= 50 N on both sides
MIN_RUN = 200             # shortest unloaded stretch used (ms)
X_RANGE = (-508.0, 1005.8)


def unloaded_mask(f):
    small = np.abs(f) < UNLOADED_ABS_N
    small &= np.isfinite(f)
    bad = ~small
    # dilate the loaded set by GUARD samples on both sides
    c = np.concatenate(([0], np.cumsum(bad)))
    i = np.arange(len(f))
    lo, hi = np.clip(i - GUARD, 0, len(f)), np.clip(i + GUARD + 1, 0, len(f))
    clear = (c[hi] - c[lo]) == 0
    # keep runs of at least MIN_RUN samples
    out = np.zeros_like(clear)
    start = None
    for k, v in enumerate(np.append(clear, False)):
        if v and start is None:
            start = k
        elif not v and start is not None:
            if k - start >= MIN_RUN:
                out[start:k] = True
            start = None
    return out


def welch_psd(x, fs=100.0, nseg=128):
    x = x - np.polyval(np.polyfit(np.arange(len(x)), x, 2), np.arange(len(x)))
    win = np.hanning(nseg)
    segs = [x[s:s + nseg] * win for s in range(0, len(x) - nseg + 1, nseg // 2)]
    if not segs:
        return None
    P = np.mean([np.abs(np.fft.rfft(s)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(nseg, 1 / fs), P


proto = json.loads(Path(sys.argv[1]).read_bytes())
members = proto['data_sources'][0]['local_consumed_walks_verified_2026_11_27']['members']
walks = []
psd_acc = {}
for m in members:
    w = vc_read.read(vc_read.walk_path(m['archive_member']), with_platform_check=False)
    f = w['force_up_n']
    s = w['markers_mm']['SACR']
    ok = np.isfinite(s).all(axis=1)
    disp = s[ok][-1] - s[ok][0]
    direction = 1 if disp[0] > 0 else -1
    inside = ok & (s[:, 0] >= X_RANGE[0]) & (s[:, 0] <= X_RANGE[1])
    t_in = np.flatnonzero(inside)
    speed = float(abs(s[t_in[-1], 0] - s[t_in[0], 0]) / ((t_in[-1] - t_in[0]) / 100.0)) if len(t_in) > 10 else None
    rec = {'subject_code': m['subject_code'], 'trial': m['author_trial_index'], 'samples': int(len(f)),
           'direction_x': direction, 'sacrum_y_over_plates_mm': float(np.mean(s[inside, 1])) if inside.any() else None,
           'speed_over_plates_m_s': round(speed / 1000, 3) if speed else None, 'plates': []}
    for k in range(4):
        col = f[:, k]
        zeroed = bool(np.all(col == 0.0))
        um = unloaded_mask(col)
        loaded = col > 50.0
        first = int(np.argmax(loaded)) if loaded.any() else None
        d1 = np.diff(col[um]) if um.sum() > 2 else np.array([])
        x = col[um]
        ac1 = float(np.corrcoef(x[:-1], x[1:])[0, 1]) if len(x) > 10 and np.std(x) > 0 else None
        rec['plates'].append({'plate': k + 1, 'zeroed_channel': zeroed, 'loaded_above_50N': bool(loaded.any()),
                              'first_load_ms': first, 'unloaded_samples': int(um.sum()),
                              'offset_n': float(np.mean(x)) if len(x) else None,
                              'sd_n': float(np.std(x)) if len(x) else None, 'lag1_autocorr': ac1})
    # heel/toe marker heights near the lowest point (stance) and marker spectra
    for name in ('LHEE', 'RHEE', 'LTOE', 'RTOE'):
        a = w['markers_mm'].get(name)
        if a is None:
            continue
        z = a[:, 2][np.isfinite(a[:, 2])]
        rec.setdefault('marker_z_p05_mm', {})[name] = float(np.percentile(z, 5))
        for ax in (0, 2):
            col = a[:, ax]
            if np.isfinite(col).all() and len(col) >= 128:
                r = welch_psd(col)
                if r is not None:
                    psd_acc.setdefault((name[1:], ax), []).append(r[1] / r[1].sum())
                    freqs = r[0]
    walks.append(rec)

# summaries
dirs = np.array([w['direction_x'] for w in walks])
summary = {'walks': len(walks), 'people': len({w['subject_code'] for w in walks}),
           'share_walking_plus_x': float(np.mean(dirs > 0)),
           'sacrum_y_over_plates_mm': {}, 'speed_over_plates_m_s': {}, 'plates': {}, 'marker_z_p05_mm': {}}
for d, name in ((1, 'plus_x'), (-1, 'minus_x')):
    ys = np.array([w['sacrum_y_over_plates_mm'] for w in walks if w['direction_x'] == d and w['sacrum_y_over_plates_mm'] is not None])
    sp = np.array([w['speed_over_plates_m_s'] for w in walks if w['direction_x'] == d and w['speed_over_plates_m_s']])
    summary['sacrum_y_over_plates_mm'][name] = {'n': int(len(ys)), 'mean': float(ys.mean()), 'sd': float(ys.std()), 'min': float(ys.min()), 'max': float(ys.max())}
    summary['speed_over_plates_m_s'][name] = {'n': int(len(sp)), 'mean': float(sp.mean()), 'min': float(sp.min()), 'max': float(sp.max())}
for k in range(4):
    rows = [w['plates'][k] for w in walks]
    live = [r for r in rows if not r['zeroed_channel'] and r['offset_n'] is not None]
    summary['plates'][str(k + 1)] = {
        'zeroed_channel_walks': int(sum(r['zeroed_channel'] for r in rows)),
        'loaded_above_50N_walks': int(sum(r['loaded_above_50N'] for r in rows)),
        'live_channel_walks_with_unloaded_stretch': len(live),
        'offset_n': {'mean': float(np.mean([r['offset_n'] for r in live])), 'sd': float(np.std([r['offset_n'] for r in live])),
                     'min': float(np.min([r['offset_n'] for r in live])), 'max': float(np.max([r['offset_n'] for r in live]))} if live else None,
        'sd_n': {'median': float(np.median([r['sd_n'] for r in live])), 'min': float(np.min([r['sd_n'] for r in live])),
                 'max': float(np.max([r['sd_n'] for r in live]))} if live else None,
        'pairs_offset_sd_n': [[round(r['offset_n'], 4), round(r['sd_n'], 4)] for r in live]}
for name in ('LHEE', 'RHEE', 'LTOE', 'RTOE'):
    v = [w['marker_z_p05_mm'][name] for w in walks if name in w.get('marker_z_p05_mm', {})]
    summary['marker_z_p05_mm'][name] = {'n': len(v), 'median': float(np.median(v)), 'min': float(np.min(v)), 'max': float(np.max(v))}
spectra = {}
for (mk, ax), lst in psd_acc.items():
    P = np.mean(lst, axis=0)
    db = 10 * np.log10(P / P.max())
    spectra[f'{mk}_{"xz"[ax // 2]}'] = {'walk_marker_series': len(lst), 'freq_hz': freqs.round(4).tolist(), 'mean_normalised_psd_db': db.round(2).tolist(),
                                        'first_freq_below_minus60db_hz': float(freqs[np.argmax(db < -60)]) if (db < -60).any() else None,
                                        'first_freq_below_minus80db_hz': float(freqs[np.argmax(db < -80)]) if (db < -80).any() else None}
summary['marker_spectra'] = spectra
summary['unloaded_stretch_rule'] = f'|F| < {UNLOADED_ABS_N} N with no sample >= {UNLOADED_ABS_N} N within {GUARD} ms on either side, runs of at least {MIN_RUN} ms'
out = {'schema': 'physics-source-s0-lab-facts', 'scope': 'training people only (18 people, 54 walks); no reserved data',
       'summary': summary, 'walks': walks}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + '\n')
s = dict(summary); s.pop('marker_spectra')
for k in s['plates']: s['plates'][k].pop('pairs_offset_sd_n')
print(json.dumps(s, indent=1))
for k, v in spectra.items(): print(k, v['walk_marker_series'], v['first_freq_below_minus60db_hz'], v['first_freq_below_minus80db_hz'])

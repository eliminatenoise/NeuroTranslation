"""Variant K lag check (PROTOCOL.md 6; S0): how much of a zero-lag low-pass filter's impulse response lies beyond a
given lag, for the filter that matches the training people's marker spectra (part 0a: second-order Butterworth run
forward and backward, cutoff 5.5 Hz at 100 Hz, chosen so that the simulated -60 dB spectral point matches the 18
training people). A marker frame taken L ms before the issue time carries, from samples after the issue time, at most
the share of the filter's absolute impulse-response area beyond L. Reported for cutoffs 4-8 Hz and lags 50-300 ms.
The published processing filter of the cohort is not documented in the files read here; this measures the matched
stand-in, not the original filter. NumPy/SciPy only. Usage: python -I variant_k_lag.py <out json>"""
import json
import sys

import numpy as np
from scipy.signal import butter, filtfilt

FS = 100.0
out = {'schema': 'physics-source-s0-variant-k-lag', 'filter': 'Butterworth order 2, forward-backward (zero lag), fs 100 Hz',
       'matched_cutoff_hz_part0a': 5.5, 'rows': []}
for fc in (4.0, 5.0, 5.5, 6.0, 7.0, 8.0):
    b, a = butter(2, fc / (FS / 2))
    x = np.zeros(2001)
    x[1000] = 1.0
    h = filtfilt(b, a, x)
    area = np.abs(h).sum()
    row = {'cutoff_hz': fc}
    for lag_ms in (50, 100, 150, 200, 300):
        k = int(round(lag_ms / 10.0))
        row[f'share_beyond_{lag_ms}ms'] = float(np.abs(h[1000 + k + 1:]).sum() / area)
    out['rows'].append(row)
m = [r for r in out['rows'] if r['cutoff_hz'] == 5.5][0]
out['matched_filter_share_beyond_100ms'] = m['share_beyond_100ms']
out['rule_proposed_for_binding'] = ('lag = smallest multiple of 10 ms at which the matched filter (cutoff from the training-people '
                                    'spectra) leaves at most 1% of its absolute impulse-response area beyond the lag; '
                                    'variant K is dropped if the published processing filter is documented and its support is longer')
for lag in range(50, 401, 10):
    b, a = butter(2, 5.5 / (FS / 2))
    x = np.zeros(2001)
    x[1000] = 1.0
    h = filtfilt(b, a, x)
    if np.abs(h[1000 + lag // 10 + 1:]).sum() / np.abs(h).sum() <= 0.01:
        out['lag_ms_at_1pct_matched_filter'] = lag
        break
open(sys.argv[1], 'w').write(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))

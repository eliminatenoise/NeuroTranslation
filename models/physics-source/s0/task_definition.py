"""The measured walking-force task as PROTOCOL.md section 6 defines it, written from the protocol text.

This is a stand-in for the walking-scale input adapter, which is not committed yet. At binding the committed adapter
is imported by sha256 and governs; every check that uses this file must then be repeated with that adapter.

Clock: the native 1 kHz analog grid of one walk (or one simulated traversal). Plates 1-4, upward vertical force in N.
- Issue times t = 199 + 20k. Inputs: ten non-overlapping 20 ms means of the target plate's force over samples
  t-199..t, and the plate state at t built from samples through t only.
- Plate state: unknown until 20 consecutive samples lie within -10..+10 N (unloaded). From unloaded, the first sample
  at or above +20 N starts a candidate load; it becomes a confirmed new load (dated at the crossing) if the next 19
  samples also stay at or above +20 N, otherwise the plate returns to unloaded. A loaded plate needs another
  20-sample unloaded stretch before a new load can start. An invalid sample resets the state to unknown.
- New-load label at t: positive if a confirmed onset falls in t+1..t+100 (state known at t, valid samples through the
  confirmation); negative if the state is known at t, samples are valid through t+119 and no onset qualifies; else
  unknown. A candidate load still pending at t leaves the label unknown.
- Impulse target: sum of the force over t+1..t+100 times 0.001 s (N*s), if all 100 samples are valid.
"""
import numpy as np

HZ = 1000
BIN = 20
HISTORY = 200
HORIZON = 100
DWELL = 20
UNLOADED_LIMIT_N = 10.0
LOAD_N = 20.0
UNKNOWN, UNLOADED, PENDING, LOADED = 0, 1, 2, 3
STATE_NAMES = ('unknown', 'unloaded', 'pending', 'loaded')


def plate_states(force, valid):
    """Per-sample state of each plate after reading that sample, and confirmed onsets as (crossing, confirmation)."""
    n, p = force.shape
    states = np.zeros((n, p), dtype=np.int8)
    onsets = []
    for j in range(p):
        x, ok = force[:, j], valid[:, j]
        st, run, cross = UNKNOWN, 0, -1
        found = []
        for i in range(n):
            if not ok[i]:
                st, run, cross = UNKNOWN, 0, -1
            elif st in (UNKNOWN, LOADED):
                run = run + 1 if -UNLOADED_LIMIT_N <= x[i] <= UNLOADED_LIMIT_N else 0
                if run >= DWELL:
                    st = UNLOADED
            elif st == UNLOADED:
                if x[i] >= LOAD_N:
                    st, cross = PENDING, i
            else:  # PENDING
                if x[i] < LOAD_N:
                    st, cross = UNLOADED, -1
                elif i - cross == DWELL - 1:
                    found.append((cross, i))
                    st, run = LOADED, 0
            states[i, j] = st
        onsets.append(np.array(found, dtype=np.int64).reshape(-1, 2))
    return states, onsets


def issue_ticks(n_samples):
    return np.arange(HISTORY - 1, n_samples, BIN, dtype=np.int64)


def issue_inputs(force, valid=None, through=None):
    """Inputs at every issue time, using samples up to each issue only (and nothing after `through`, if given)."""
    force = np.asarray(force, dtype=np.float64)
    valid = np.isfinite(force) if valid is None else (np.asarray(valid, bool) & np.isfinite(force))
    if through is not None:
        force, valid = force[:through + 1], valid[:through + 1]
    ticks = issue_ticks(len(force))
    k, p = len(ticks), force.shape[1]
    bins = np.full((k, HISTORY // BIN, p), np.nan)
    bins_ok = np.zeros((k, p), dtype=bool)
    states, _ = plate_states(force, valid)
    for r, t in enumerate(ticks):
        seg = force[t - HISTORY + 1:t + 1].reshape(HISTORY // BIN, BIN, p)
        sv = valid[t - HISTORY + 1:t + 1].reshape(HISTORY // BIN, BIN, p).all(axis=1)
        m = np.where(sv, np.where(np.isfinite(seg), seg, 0.0).mean(axis=1), np.nan)
        bins[r] = m
        bins_ok[r] = sv.all(axis=0)
    return {'issue_tick': ticks, 'force_bins_n': bins, 'inputs_ok': bins_ok,
            'state_at_issue': states[ticks] if k else np.zeros((0, p), np.int8)}


def issue_targets(force, ticks, valid=None):
    force = np.asarray(force, dtype=np.float64)
    valid = np.isfinite(force) if valid is None else (np.asarray(valid, bool) & np.isfinite(force))
    n, p = force.shape
    states, onsets = plate_states(force, valid)
    new = np.full((len(ticks), p), np.nan)
    imp = np.full((len(ticks), p), np.nan)
    onset_tick = np.full((len(ticks), p), -1, dtype=np.int64)
    for r, t in enumerate(ticks):
        a, b = t + 1, t + HORIZON + 1                     # target samples a..b-1
        if b <= n:
            whole = valid[a:b].all(axis=0)
            imp[r, whole] = force[a:b][:, whole].sum(axis=0) / HZ
        for j in range(p):
            if states[t, j] not in (UNLOADED, LOADED):
                continue
            ev = onsets[j]
            hit = ev[(ev[:, 0] >= a) & (ev[:, 0] < b)]
            if len(hit):
                c, conf = hit[0]
                if valid[a:conf + 1, j].all():
                    new[r, j], onset_tick[r, j] = 1.0, c
            elif b + DWELL - 1 <= n and valid[a:b + DWELL - 1, j].all():
                new[r, j] = 0.0
    return {'new_load': new, 'impulse_ns': imp, 'onset_tick': onset_tick}


def walk_rows(force, valid=None):
    """One row per (issue, plate), plates numbered 1-4, with inputs, masks and targets."""
    x = issue_inputs(force, valid)
    y = issue_targets(force, x['issue_tick'], valid)
    k, p = x['inputs_ok'].shape
    return {'issue_tick': np.repeat(x['issue_tick'], p), 'plate': np.tile(np.arange(1, p + 1, dtype=np.int8), k),
            'force_bins_n': x['force_bins_n'].transpose(0, 2, 1).reshape(k * p, HISTORY // BIN),
            'inputs_ok': x['inputs_ok'].reshape(-1), 'state_at_issue': x['state_at_issue'].reshape(-1),
            'new_load': y['new_load'].reshape(-1), 'impulse_ns': y['impulse_ns'].reshape(-1)}


def future_replacement_test(force, rng, n_issues=None):
    """Replace every sample after an issue time with other values; the issued inputs and state at that time must not
    change. Returns the number of issue times tested and the number that changed."""
    force = np.asarray(force, dtype=np.float64)
    ref = issue_inputs(force)
    ticks = ref['issue_tick']
    pick = ticks if n_issues is None or n_issues >= len(ticks) else rng.choice(ticks, n_issues, replace=False)
    changed = 0
    for t in pick:
        alt = force.copy()
        alt[t + 1:] = rng.normal(0.0, 500.0, size=alt[t + 1:].shape)
        if len(alt) > t + 1:
            alt[t + 1] = np.nan                            # also a missing sample right after the issue
        got = issue_inputs(alt)
        r = int(np.flatnonzero(ticks == t)[0])
        same = (np.array_equal(got['force_bins_n'][r], ref['force_bins_n'][r], equal_nan=True)
                and np.array_equal(got['inputs_ok'][r], ref['inputs_ok'][r])
                and np.array_equal(got['state_at_issue'][r], ref['state_at_issue'][r]))
        changed += not same
    return int(len(pick)), int(changed)

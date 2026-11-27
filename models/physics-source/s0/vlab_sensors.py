"""Virtual Van Criekinge laboratory, sensor side (PROTOCOL.md section 7.2). NumPy (and SciPy for the marker filter).

From a recorded simulated walk (vlab_record.py) this builds:
- plate layouts: the four plates with the measured laboratory corners, repeated about every 3.5 m along the walker's
  path, each repeat shifted by a uniform offset of up to +-0.4 m along and +-0.1 m across the path, and walked in the
  laboratory's +x or -x direction with the share measured in the training people's walks;
- per-plate upward vertical force at 1 kHz: the sum of the foot-floor contact forces whose contact point lies inside
  the plate (a foot straddling two plates splits its load between them);
- traversal crops of 2.1 to 4.2 s centred on each layout crossing, after the 2 s warm-up;
- plate offset and noise drawn from the training people's unloaded stretches;
- Plug-in Gait heel and toe markers in the layout's laboratory frame at 100 Hz, with 1 to 2 mm noise and a zero-lag
  low-pass filter.
All outputs are simulated values and are labelled so.

Placement uses the walker's whole path (smoothed over 1 s). The plates are virtual and never act on the body, so this
fixes where the floor sensors are, not what any input at an issue time contains.
"""
import hashlib
import numpy as np

PLATES_LAB_MM = {1: (-508.0, 0.0, 0.0, 463.6), 2: (0.0, 508.0, 0.0, 463.6),
                 3: (-254.0, 254.0, -463.6, 0.0), 4: (508.0, 1005.8, -17.1, 480.7)}   # x0, x1, y0, y1
X_REF_MM = (-508.0 + 1005.8) / 2                     # layout centre along the laboratory x axis
SPACING_M, ALONG_JITTER_M, ACROSS_JITTER_M = 3.5, 0.4, 0.1
WARMUP_S, CROP_S = 2.0, (2.1, 4.2)
SMOOTH_S = 1.0
HZ, POINT_HZ = 1000, 100
# Plug-in Gait heel and toe marker sites (metres, in the named body's frame). HEE: posterior calcaneus at the height of
# the toe marker; TOE: dorsum over the metatarsophalangeal joint (toes body origin). Offsets are fixed here, before any
# simulated walk, from the MyoLeg foot geometry (sole about 0.02 m below the body origins) and the measured stance
# heights of the training people's markers (LAB-FACTS: heel about 40 mm, toe about 37 mm above the floor).
MARKER_SITES = {'LHEE': ('calcn_l', (-0.015, 0.020, 0.0)), 'RHEE': ('calcn_r', (-0.015, 0.020, 0.0)),
                'LTOE': ('toes_l', (0.0, 0.017, 0.0)), 'RTOE': ('toes_r', (0.0, 0.017, 0.0))}


def seeded_rng(label):
    return np.random.default_rng(int(hashlib.sha256(label.encode()).hexdigest()[:16], 16))


def smooth_path(pelvis_xy, hz=HZ, window_s=SMOOTH_S):
    w = int(window_s * hz)
    k = np.ones(w) / w
    pad = np.pad(pelvis_xy, ((w // 2, w - 1 - w // 2), (0, 0)), mode='edge')
    sm = np.column_stack([np.convolve(pad[:, i], k, mode='valid') for i in range(2)])
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(sm, axis=0), axis=1))))
    return sm, s


class Layout:
    """One repeat of the four-plate layout; maps laboratory millimetres to world metres and back."""

    def __init__(self, centre, u, direction, y_line_mm):
        self.c, self.u = np.asarray(centre, float), np.asarray(u, float) / np.linalg.norm(u)
        self.n = np.array([-self.u[1], self.u[0]])     # left of the walker
        self.d, self.y_line = int(direction), float(y_line_mm)

    def lab_to_world(self, x_mm, y_mm):
        along = self.d * (np.asarray(x_mm) - X_REF_MM) / 1000.0
        lat = self.d * (np.asarray(y_mm) - self.y_line) / 1000.0
        return self.c + np.multiply.outer(along, self.u) + np.multiply.outer(lat, self.n)

    def world_to_lab(self, xy):
        rel = np.asarray(xy, float) - self.c
        along, lat = rel @ self.u * 1000.0, rel @ self.n * 1000.0
        return X_REF_MM + self.d * along, self.y_line + self.d * lat

    def plate_of(self, xy):
        """Plate number (1-4) for each world point, 0 if outside every plate (half-open edges, no double counting)."""
        x, y = self.world_to_lab(xy)
        out = np.zeros(len(x), dtype=np.int8)
        for k, (x0, x1, y0, y1) in PLATES_LAB_MM.items():
            out[(x >= x0) & (x < x1) & (y >= y0) & (y < y1) & (out == 0)] = k
        return out


def build_layouts(pelvis_xy, rng, share_plus_x, y_line_mm, hz=HZ):
    sm, s = smooth_path(pelvis_xy, hz)
    i0 = int(WARMUP_S * hz)
    layouts, centres = [], []
    j = 1
    while True:
        s_nom = s[i0] + SPACING_M * j
        if s_nom > s[-1]:
            break
        s_c = s_nom + rng.uniform(-ALONG_JITTER_M, ALONG_JITTER_M)
        d = 1 if rng.uniform() < share_plus_x else -1
        across = rng.uniform(-ACROSS_JITTER_M, ACROSS_JITTER_M)
        j += 1
        if not (s[i0] <= s_c <= s[-1]):
            continue
        near = (s >= s_c - SPACING_M / 2) & (s <= s_c + SPACING_M / 2)
        pts = sm[near]
        u = np.linalg.svd(pts - pts.mean(axis=0), full_matrices=False)[2][0]
        if np.dot(u, pts[-1] - pts[0]) < 0:
            u = -u
        ic = int(np.searchsorted(s, s_c))
        lay = Layout(sm[ic] + across * np.array([-u[1], u[0]]), u, d, y_line_mm[d])
        layouts.append(lay)
        centres.append({'arc_m': float(s_c), 'crossing_step': ic, 'direction_x': d, 'across_offset_m': float(across),
                        'heading_deg': float(np.degrees(np.arctan2(u[1], u[0])))})
    return layouts, centres, s


def plate_signals(contacts, layouts, n_steps):
    """contacts: rows (step, body, side, x, y, z, fz_up). Foot contacts only (side >= 0)."""
    foot = contacts[contacts[:, 2] >= 0]
    steps = foot[:, 0].astype(np.int64)
    out = np.zeros((len(layouts), n_steps, 4))
    for j, lay in enumerate(layouts):
        k = lay.plate_of(foot[:, 3:5])
        for p in range(1, 5):
            sel = k == p
            np.add.at(out[j, :, p - 1], steps[sel], foot[sel, 6])
    return out


def crops(centres, n_steps, rng, hz=HZ):
    out = []
    for j, c in enumerate(centres):
        length = int(round(rng.uniform(*CROP_S) * 100)) * 10      # whole 10 ms point frames
        start = int(round((c['crossing_step'] - length / 2) / 10)) * 10
        ok = start >= int(WARMUP_S * hz) and start + length <= n_steps
        out.append({'layout': j, 'start_step': start, 'samples': length, 'inside_steady_walk': bool(ok)})
    return out


def noise_pairs(lab_facts):
    """Per plate, the (offset, SD) pairs of every training walk's unloaded stretches (zeroed channels give (0, 0))."""
    pairs = {k: [] for k in range(1, 5)}
    for w in lab_facts['walks']:
        for p in w['plates']:
            if p['offset_n'] is not None:
                pairs[p['plate']].append((p['offset_n'], p['sd_n']))
    return {k: np.asarray(v) for k, v in pairs.items()}


def add_plate_noise(force, pairs, rng):
    noisy = force.copy()
    drawn = []
    for p in range(4):
        off, sd = pairs[p + 1][rng.integers(len(pairs[p + 1]))]
        noisy[:, p] += off + sd * rng.standard_normal(len(force))
        drawn.append([float(off), float(sd)])
    return noisy, drawn


def markers_lab(marker_world_m, marker_step, layout, start_step, samples, rng, cutoff_hz, sd_range_mm=(1.0, 2.0)):
    """Heel/toe markers of one traversal in its layout's laboratory frame, mm, 100 Hz, noise then zero-lag low-pass."""
    from scipy.signal import butter, filtfilt
    frames = (marker_step >= start_step) & (marker_step < start_step + samples)
    out = {}
    sd = rng.uniform(*sd_range_mm)
    b, a = butter(2, cutoff_hz / (POINT_HZ / 2))
    for name, xyz in marker_world_m.items():
        w = xyz[frames]
        x, y = layout.world_to_lab(w[:, :2])
        lab = np.column_stack([x, y, w[:, 2] * 1000.0]) + sd * rng.standard_normal((len(w), 3))
        out[name] = filtfilt(b, a, lab, axis=0)
    return out, float(sd)

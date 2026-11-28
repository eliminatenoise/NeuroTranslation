"""Build model inputs from the published 30 Hz image landmarks and an earlier optical calibration."""
import csv
import io
from io import BytesIO
from pathlib import Path
import numpy as np
FPS, DELAY, HORIZON, HISTORY, CHANNELS = 30, 10, 4, 16, 64
LOOKBACK = np.arange(14, -1, -2)
CAL = np.r_[180:480, 540:840]
LAGS = np.arange(-150, 151)
WINDOWS = ((6, 16), (18, 28), (30, 40))
AUX = (0, 1, 2, 3, 5)
VIEWS = ("front", "side")
ACTION = ("HighKnees", "JumpingJacks", "Lunges", "Squat", "Walk_2km", "Walk_5km", "Walk_8km")
NAMES = ("shoulder","elbow","wrist","hip","knee","ankle")
MARKERS = [("LSHO",),("RSHO",),("LELB",),("RELB",),("LWRA","LWRB"),("RWRA","RWRB"),
           ("LASI",),("RASI",),("LKNE",),("RKNE",),("LANK",),("RANK",)]


def open_data(archive, member):
    return io.TextIOWrapper(archive.open(member), encoding="utf-8-sig", newline="")

def read_phone(archive, member):
    rows = []
    people = set()
    with open_data(archive, member) as stream:
        reader = csv.reader(stream)
        if next(reader)[:6] != ["frame", "person", "keypoint", "x", "y", "confidence"]:
            raise ValueError("Unexpected columns in the archived phone track.")
        for row in reader:
            point = int(row[2]) - 5
            if 0 <= point < len(MARKERS):
                frame, x, y, confidence = int(row[0]), *map(float, row[3:6])
                if frame < 0:
                    raise ValueError("Invalid camera frame.")
                people.add(row[1])
                rows.append((frame, point, x, -y, confidence))
    if len(people) != 1 or not rows:
        raise ValueError("Unable to identify one tracked body.")
    a = np.asarray(rows)
    fr, pt = a[:, 0].astype(int), a[:, 1].astype(int)
    if np.unique(fr * len(MARKERS) + pt).size != len(fr):
        raise ValueError("A camera frame repeats a landmark.")
    out = np.full((fr.max() + 1, len(MARKERS), 3), np.nan, dtype=np.float32)
    out[fr, pt] = a[:, 2:]
    invalid = (~np.isfinite(out).all(axis=2) | (out[:, :, 0] == 0)
               | (out[:, :, 1] == 0) | (out[:, :, 2] <= .8))
    out[invalid, :2] = np.nan
    return out

def read_optical(archive, member):
    with open_data(archive, member) as stream:
        stream.readline()
        fields = stream.readline().strip().split()
        metadata = dict(zip(fields, stream.readline().strip().split(), strict=True))
        names = stream.readline().rstrip("\r\n").split("\t")
        stream.readline()
        if metadata["Units"] != "m" or float(metadata["DataRate"]) <= 0:
            raise ValueError("Unexpected units or sampling rate.")
        available = [name for group in MARKERS for name in group if name in names]
        cols = [0, 1] + [names.index(name) + axis for name in available for axis in range(3)]
        data = np.genfromtxt(stream, delimiter="\t", usecols=cols, invalid_raise=True)
    data = data[np.isfinite(data[:, 0])]
    time_s = data[:, 1] - data[0, 1]
    if (np.any(np.diff(data[:, 0]) <= 0) or not np.isfinite(time_s).all()
            or np.any(np.diff(time_s) <= 0) or len(time_s) != int(metadata["NumFrames"])):
        raise ValueError("Optical frame numbers and times failed validation.")
    raw = data[:, 2:].reshape(len(data), -1, 3) * 1000
    raw[np.all(raw == 0, axis=2)] = np.nan
    body = np.full((len(data), len(MARKERS), 3), np.nan)
    for i, group in enumerate(MARKERS):
        if all(n in available for n in group):
            body[:, i] = raw[:, [available.index(n) for n in group]].mean(axis=1)
    grid = np.arange(int(np.floor(time_s[-1] * FPS)) + 1) / FPS
    right = np.searchsorted(time_s, grid).clip(1, len(time_s) - 1)
    left = right - 1
    gap = time_s[right] - time_s[left]
    fraction = ((grid - time_s[left]) / gap)[:, None, None]
    interp = body[left] * (1 - fraction) + body[right] * fraction
    exact_left = np.isclose(grid, time_s[left], atol=1e-6, rtol=0)
    exact_right = np.isclose(grid, time_s[right], atol=1e-6, rtol=0)
    interp[exact_left] = body[left[exact_left]]
    interp[exact_right] = body[right[exact_right]]
    rate = float(metadata["DataRate"])
    interp[(gap > 1.6 / rate) & ~exact_left & ~exact_right] = np.nan
    return interp.astype(np.float32), rate

class CalibrationExcerpt:
    def __init__(self, archive, member):
        with archive.open(member) as raw:
            self.header = [raw.readline() for _ in range(5)]
            keys = self.header[1].strip().split()
            fields = self.header[2].strip().split()
            self.rows = []
            first = None
            for line in raw:
                parts = line.split(b"\t", 2)
                if len(parts) < 2 or not parts[0].strip().isdigit():
                    continue
                t = float(parts[1])
                if first is None:
                    first = t
                if t - first > 45.05:
                    break
                self.rows.append(line)
        self.declared_frames = int(fields[keys.index(b"NumFrames")])
        fields[keys.index(b"NumFrames")] = str(len(self.rows)).encode()
        self.header[2] = b"\t".join(fields) + b"\n"

    def open(self, unused):
        return BytesIO(b"".join(self.header + self.rows))

class NumberedRows:
    def __init__(self, archive, member):
        with archive.open(member) as f:
            header = [f.readline() for _ in range(5)]
            lines = list(f)
        keys, values = header[1].split(), header[2].split()
        declared = int(values[keys.index(b"NumFrames")])
        rate = float(values[keys.index(b"DataRate")])
        count = len(lines)
        if not 0 < count < declared:
            raise ValueError("This is not a short export.")
        for frame, line in enumerate(lines, 1):
            fields = line.split(b"\t", 2)
            if int(fields[0]) != frame or abs(float(fields[1]) - (frame - 1) / rate) > 1e-6:
                raise ValueError("The recorded prefix is not complete and uniform.")
        values[keys.index(b"NumFrames")] = str(count).encode()
        header[2] = b"\t".join(values) + b"\n"
        self.bytes = b"".join(header + lines)
        self.info = {"declared": declared, "observed": count, "rate_hz": rate,
                     "missing_trailing_source_frames": declared - count,
                     "last_observed_second": (count - 1) / rate}

    def open(self, _member):
        return BytesIO(self.bytes)

def padded(a, start, end):
    result = np.full((end - start, a.shape[1]), np.nan)
    left, right = max(0, start), min(len(a), end)
    if left < right:
        result[left - start:right - start] = a[left:right]
    return result

def correlations(a, b):
    """Pairwise-complete Pearson correlations for every shift of the longer array."""
    am, bm = np.isfinite(a), np.isfinite(b)
    if am.sum() < 90 or bm.sum() < 90:
        return np.full(len(LAGS), np.nan)
    av = np.where(am, a - np.mean(a[am]), 0.)
    bv = np.where(bm, b - np.mean(b[bm]), 0.)
    am, bm = am.astype(float), bm.astype(float)
    dot = lambda x, y: np.correlate(x, y, mode="valid")
    n = dot(bm, am)
    safe_n = n.clip(min=1)
    asum, bsum = dot(bm, av), dot(bv, am)
    numerator = dot(bv, av) - asum * bsum / safe_n
    va = np.maximum(0, dot(bm, av * av) - asum * asum / safe_n)
    vb = np.maximum(0, dot(bv * bv, am) - bsum * bsum / safe_n)
    denom = np.sqrt(va * vb)
    return np.divide(numerator, denom, out=np.full(len(LAGS), np.nan),
                     where=(n >= 90) & (denom > 1e-8)).clip(-1, 1)

def mean_valid(a, minimum=1):
    count = np.isfinite(a).sum(axis=0)
    return np.divide(np.nansum(a, axis=0), count, where=count >= minimum,
                     out=np.full(count.shape, np.nan))

def scores(phone, markers, window):
    s, e = (w * FPS for w in window)
    a = padded(phone, s - 3, e)
    b = padded(markers, s + LAGS[0] - 3, e + LAGS[-1])
    position = np.full((len(NAMES), 2, len(LAGS)), np.nan)
    motion = position.copy()
    for point in range(2 * len(NAMES)):
        x, y = a[:, point], b[:, point]
        xf, yf = x[np.isfinite(x)], y[np.isfinite(y)]
        if len(xf) < 90 or len(yf) < 90:
            continue
        if np.ptp(np.quantile(xf, [.1, .9])) < 3 or np.ptp(np.quantile(yf, [.1, .9])) < 6:
            continue
        region, side = divmod(point, 2)
        p = correlations(x[3:], y[3:])
        d = correlations(x[3:] - x[:-3], y[3:] - y[:-3])
        position[region, side] = p
        motion[region, side] = .5 * (p + d)
    # Weight regions equally after averaging their two sides. A noisy hand with
    # many samples cannot dominate the timing estimated from the other regions.
    region = np.stack([mean_valid(motion[k]) for k in AUX])
    return mean_valid(region, minimum=2), mean_valid(position[4])

def peak(curve):
    if not np.isfinite(curve).any():
        return None
    i = int(np.nanargmax(curve))
    other = curve[(np.abs(LAGS - LAGS[i]) > 6) & np.isfinite(curve)]
    if len(other) == 0:
        return None
    return {"lag": int(LAGS[i]), "value": float(curve[i]), "gap": float(curve[i] - max(other))}

def align(phone, marker):
    regions = [scores(phone, marker, w) for w in WINDOWS]
    peaks = [peak(r[0]) for r in regions[:2]]
    admission = all(p and abs(p["lag"]) < LAGS[-1] and p["value"] >= .65
                    and p["gap"] >= .03 for p in peaks)
    out = {"early": peaks, "independent_knee": None, "lag": None, "eligible": False}
    if not all(peaks):
        return out
    # Resolve half-frame ties in the same direction after a change in clock origin.
    lag = (peaks[0]["lag"] + peaks[1]["lag"] + 1) // 2
    curve = regions[2][1]
    value = curve[lag - LAGS[0]]
    near = (np.abs(LAGS - lag) <= 5) & np.isfinite(curve)
    if not np.isfinite(value) or not near.any():
        return out
    local_best = int(LAGS[near][np.argmax(curve[near])])
    gap = float(np.nanmax(curve) - value)
    check = {"correlation": float(value), "best_local_lag": local_best, "gap_from_global_best": gap}
    out.update(lag=lag, independent_knee=check,
               eligible=bool(admission and abs(peaks[0]["lag"] - peaks[1]["lag"]) <= 2
                             and value >= .65 and abs(local_best - lag) <= 2 and gap <= .05))
    return out

def quality_mask(camera):
    visible = np.isfinite(camera[:, :, :2]).all(axis=2)
    # The archive's 11-position centered filter worked on valid detections.
    # Use a centered value only inside a contiguous run of confident detections.
    return np.stack([np.convolve(visible[:, i].astype(int), np.ones(11, int), "same") == 11
                     for i in range(visible.shape[1])], axis=1)

def calibrate(camera, early_marker_y, lag, pair):
    times = CAL[(CAL < len(camera)) & (CAL + lag >= 0) & (CAL + lag < len(early_marker_y))]
    x, y = camera[times, pair, 1], early_marker_y[times + lag, pair]
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 90:
        return None
    x, y = x[ok].astype(float), y[ok].astype(float)
    middle = float(np.mean(x))
    x -= middle
    if x @ x <= 0:
        return None
    scale = float((x @ (y - np.mean(y))) / (x @ x))
    if not np.isfinite(scale) or scale <= 0:
        return None
    return scale, middle

def phase_replay(y, center):
    """Match each current trajectory to measured earlier trajectories in the same phone."""
    prior_lags = np.arange(20, 241)
    trace = np.stack([np.roll(y, k) for k in (0, 2, 4, 8, 12, 16)], axis=1)
    ans = np.zeros((len(center), 3), dtype=np.float32)
    for offset in range(0, len(center), 192):
        current = center[offset:offset + 192]
        j = current[:, None] - prior_lags
        # Even the end of each comparison response precedes the last camera
        # position exposed to this issue. All original indices are positive.
        distance = np.sqrt(np.mean((trace[j] - trace[current, None]) ** 2, axis=2))
        delta = y[j + DELAY + HORIZON] - y[j + DELAY]
        distance[~np.isfinite(delta) | ~np.isfinite(distance)] = np.inf
        weight = np.zeros(len(current))
        total = np.zeros(len(current))
        first = np.full(len(current), np.inf)
        row = np.arange(len(current))
        for rank in range(5):
            k = np.argmin(distance, axis=1)
            dist = distance[row, k]
            ok = np.isfinite(dist)
            if rank == 0:
                first = dist.copy()
            w = np.where(ok, 1 / (2 + dist), 0)
            total += w * np.where(ok, delta[row, k], 0)
            weight += w
            distance[np.abs(k[:, None] - np.arange(len(prior_lags))) < 6] = np.inf
        ans[offset:offset + len(current), 0] = np.divide(total, weight, out=np.zeros(len(current)), where=weight > 0)
        ans[offset:offset + len(current), 1] = np.minimum(first, 100)
        ans[offset:offset + len(current), 2] = weight > 0
    return ans

def inputs(camera, early_marker_y, row, knee):
    pair = 8 + knee
    lag = row["lag"]
    cal = calibrate(camera, early_marker_y, lag, pair)
    if cal is None:
        return None
    scale, middle = cal
    valid = quality_mask(camera)
    # Require all knee positions used for history and the delayed filter margins.
    issue = np.arange(47 * FPS, len(camera))
    c = issue - DELAY
    keep = valid[c[:, None] - np.arange(HISTORY + 1), pair].all(axis=1)
    issue, c = issue[keep], c[keep]
    if not len(issue):
        return None
    xyz = np.where(valid[:, :, None], camera[:, :, :2], np.nan)
    y = (xyz[:, pair, 1] - middle) * scale
    x = y[c, None] - y[c[:, None] - np.arange(1, HISTORY + 1)]
    replay = phase_replay(y, c)
    t = c[:, None] - LOOKBACK
    now, prev2, prev4 = xyz[t], xyz[t - 2], xyz[t - 4]
    mask = np.isfinite(now).all(axis=3) & np.isfinite(prev2).all(axis=3) & np.isfinite(prev4).all(axis=3)
    # The horizontal change is a scaled image feature. Only the calibrated
    # vertical target has a laboratory displacement interpretation.
    delta = (now - prev2) * (scale / 30)
    delta[:, :, :, 0] *= 1 if knee == 0 else -1
    longer = (now[:, :, :, 1] - prev4[:, :, :, 1]) * (scale / 50)
    relative = (now[:, :, :, 1] - now[:, :, pair:pair + 1, 1]) * (scale / 600)
    signals = np.stack((delta[:, :, :, 0], delta[:, :, :, 1], longer, relative, camera[t, :, 2]),
                       axis=3)
    signals[~mask] = 0
    order = np.arange(12) ^ knee
    tokens = np.zeros((len(c), len(LOOKBACK), CHANNELS), dtype=np.float32)
    tokens[:, :, :60] = signals[:, :, order].reshape(len(c), len(LOOKBACK), -1).clip(-6, 6)
    tokens[:, :, 60] = np.nan_to_num(y[t] / 300).clip(-6, 6)
    tokens[:, :, 61] = 1 if row["view"] == "front" else -1
    tokens[:, :, 62] = replay[:, 1, None] / 50
    tokens[:, :, 63] = replay[:, 2, None]
    return issue, tokens, x.astype(np.float32), replay, {"scale": scale, "mean_early_y": middle}


class LocalFiles:
    def open(self, member):
        return Path(member).open("rb")


def prepare(camera_csv, marker_trc, knee_name, view, frame=None):
    camera = read_phone(LocalFiles(), camera_csv)
    prefix = CalibrationExcerpt(LocalFiles(), marker_trc)
    reference, _rate = read_optical(prefix, marker_trc)
    match = align(camera[:, :, 1].astype(float), reference[:, :, 1].astype(float))
    if not match["eligible"]:
        raise ValueError("The early camera and marker movements could not be aligned reliably.")
    knee = ("left", "right").index(knee_name)
    values = inputs(camera, reference[:34*FPS, :, 1], {"view":view,"lag":match["lag"]}, knee)
    if values is None:
        raise ValueError("No eligible camera history for this knee.")
    times, token, recent, replay, _calibration = values
    matches = np.flatnonzero(times==frame) if frame is not None else np.array([0])
    if len(matches)!=1:
        raise ValueError("The requested issue frame has no complete high-confidence knee history.")
    index=int(matches[0])
    first=np.flatnonzero((times-47*FPS)//(16*FPS)==(times[index]-47*FPS)//(16*FPS))[0]
    return {"format":"neurotranslate-phone-knee-1","tokens":token[index].tolist(),
            "recent_mm":recent[index].tolist(),"phase":replay[index].tolist(),"issue_frame":int(times[index]),
            "native_context":{"frame":int(times[first]),"tokens":token[first].tolist()}}

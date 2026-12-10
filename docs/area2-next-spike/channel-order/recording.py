"""Read the recorded Area 2 fitting and configuration windows. Source: the published Area 2 next-spike NWB reader."""
from bisect import bisect_left
import numpy as np

EXPECTED = "639b1a03ab813f96fec76681110a1634942476badc0fd4c93d406c24701f5db2"
BOUNDS = np.array([2, 5, 10, 25, 50, 100, 200, 401])
NS_PER_MS, NS_PER_S = 1_000_000, 1_000_000_000

def roles(f):
    table = f['intervals/trials']
    selected = np.flatnonzero(np.isin(table['split'][:], [b'train', b'val']))
    selected = selected[np.argsort(table['start_time'][:][selected], kind='stable')]
    assert len(selected) == 364
    assignments = np.split(selected, [len(selected) * 3 // 5, len(selected) * 3 // 5 + len(selected) // 5])
    return {int(table['id'][row]): {'role': role, 'row': int(row)}
            for role, group in zip(('fit', 'config', 'held'), assignments, strict=True) for row in group}


def allowed(data, regime):
    assert regime == 'all'
    return np.ones(len(data['trial']), dtype=bool)


def nanoseconds(seconds):
    return np.rint(np.asarray(seconds) * NS_PER_S).astype(np.int64)


class Recording:
    def __init__(self, f):
        self.file = f
        assert f['general/subject/subject_id'][()] == b'Han'
        self.trials = roles(f)
        self.units = np.flatnonzero(~f['units/heldout'][:].astype(bool))
        self.unit_ids = f['units/id'][:][self.units]
        assert len(self.units) == 49 and len(f['units/id']) == 65
        intervals = np.split(nanoseconds(f['units/obs_intervals'][:]), f['units/obs_intervals_index'][:-1])
        self.coverage = [intervals[i] for i in self.units]
        invalid = f.get('intervals/invalid_times')
        self.invalid = (np.column_stack((nanoseconds(invalid['start_time'][:]), nanoseconds(invalid['stop_time'][:])))
                        if invalid is not None else np.empty((0, 2), dtype=np.int64))
        stops = f['units/spike_times_index'][:]
        self.offsets = list(zip(np.r_[0, stops[:-1]][self.units], stops[self.units], strict=True))
        self.spikes = f['units/spike_times']
        self.streams = []
        for name, width, unit, multiplier in (('hand_pos', 2, 'meters', 10.), ('force', 3, 'Newton', 1.)):
            series = f['processing/behavior/' + name]
            assert series['starting_time'][()] == 0 and series['starting_time'].attrs['rate'] == 1000
            data = series['data']
            assert data.shape[0] == 2223449 and data.shape[1] >= width
            assert data.attrs['unit'] == unit and data.attrs.get('offset', 0.) == 0.
            assert abs(data.attrs['conversion'] * (1 if unit == 'Newton' else 1000) - multiplier) < 1e-5
            self.streams.append((data, width, multiplier))

    def ticks(self, row):
        t = self.file['intervals/trials']
        begin, end = (int(nanoseconds(t[k][row])) for k in ('start_time', 'stop_time'))
        first = (begin + NS_PER_MS - 1) // NS_PER_MS + 400
        ticks = np.arange(first, end // NS_PER_MS - 49, 50, dtype=np.int64)
        left, right = (ticks - 400) * NS_PER_MS, (ticks + 50) * NS_PER_MS
        valid = (left >= begin) & (right <= end)
        for interval in self.coverage:
            valid &= np.any((interval[:, 0] <= left[:, None]) & (interval[:, 1] >= right[:, None]), axis=1)
        valid &= ~np.any((self.invalid[:, 0] < right[:, None]) & (self.invalid[:, 1] > left[:, None]), axis=1)
        assert valid.any()
        return ticks[valid], np.flatnonzero(valid).astype(np.int32)

    def neural(self, ticks, include_events):
        clock = ticks * NS_PER_MS
        edges = clock[:, None] - np.arange(8, -1, -1) * 50 * NS_PER_MS
        counts = np.empty((len(ticks), 8, len(self.units)), dtype=np.int16)
        absent = np.iinfo(np.int64).max
        ages = np.full((len(ticks), len(self.units)), absent, dtype=np.int64)
        following = np.full_like(ages, absent) if include_events else None
        for unit, (lo, hi) in enumerate(self.offsets):
            end = clock[-1] + (50 * NS_PER_MS if include_events else 0)
            i = bisect_left(self.spikes, (int(edges[0, 0]) - 2) / NS_PER_S, int(lo), int(hi))
            j = bisect_left(self.spikes, (int(end) + 2) / NS_PER_S, i, int(hi))
            raw = self.spikes[i:j]
            events = nanoseconds(raw)
            assert np.all(events % NS_PER_MS == 0) and np.max(np.abs(raw * NS_PER_S - events), initial=0.) < .01
            events = events[(events >= edges[0, 0]) & (events < end)]
            bins = np.searchsorted(events, edges, side='left')
            counts[:, :, unit] = np.diff(bins, axis=1)
            at = bins[:, -1]
            has_recent = at > bins[:, 0]
            ages[has_recent, unit] = clock[has_recent] - events[at[has_recent] - 1]
            if include_events:
                next_time = np.r_[events, np.int64(absent)][at]
                following[:, unit] = np.where(next_time < clock + 50 * NS_PER_MS, next_time, absent)
        bins = np.searchsorted(BOUNDS * NS_PER_MS, ages, side='right').astype('u1')
        if not include_events:
            return counts, bins, None
        first = following.min(axis=1)
        real = first != absent
        return counts, bins, np.column_stack(((following == first[:, None]) & real[:, None], ~real))

    def body(self, issue):
        indices = issue[:, None] - np.arange(7, -1, -1)[None, :] * 50 - 1
        unique, inverse = np.unique(indices.ravel(), return_inverse=True)
        assert np.all(indices < issue[:, None])
        channels = [dataset[unique, :width][inverse].reshape(len(issue), 8, width) * multiplier
                    for dataset, width, multiplier in self.streams]
        return np.concatenate(channels, axis=-1)

    def make(self, role):
        if role not in {'fit', 'config'}:
            raise ValueError("The refit reader accepts fitting and configuration trials.")
        parts = []
        targets = []
        for trial, description in self.trials.items():
            if description['role'] != role:
                continue
            times, tick = self.ticks(description['row'])
            counts, age, labels = self.neural(times, True)
            ids = np.full(len(times), trial, dtype='i8')
            if labels is not None:
                assert labels.any(axis=1).all()
                targets.append({'trial': ids, 'issue_ms': times, 'event': labels})
            body = self.body(times)
            values = np.concatenate((counts, body), axis=-1)
            present = np.isfinite(values)
            assert values.shape == (len(times), 8, 54) and np.all(present[:, :, :49])
            parts.append({'trial': ids, 'issue_ms': times, 'tick': tick, 'age_bin': age,
                          'values': np.where(present, values, 0.).astype('f4'), 'present': present})
        join = lambda p: {k: np.concatenate([z[k] for z in p]) for k in p[0]} if p else {}
        return join(parts), join(targets)

"""Rebuild the two fitted readouts or extract an earlier signal history from the published Area2_Bump file."""

from argparse import ArgumentParser
from bisect import bisect_left
from hashlib import file_digest
from pathlib import Path
import json

import h5py
import numpy as np
from scipy.optimize import minimize
from scipy.special import softmax


EXPECTED = '639b1a03ab813f96fec76681110a1634942476badc0fd4c93d406c24701f5db2'
BOUNDS = np.array([2, 5, 10, 25, 50, 100, 200, 401])
NS_PER_MS, NS_PER_S = 1_000_000, 1_000_000_000
STRENGTHS = (2., 8., 32., 128.)
PENALTIES = (.0001, .001, .01, .1)
PARTS = {'neural': slice(0, 49), 'hand': slice(49, 51), 'force': slice(51, 54)}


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

    def make(self, role, held_events=False):
        assert not held_events or role == 'held'
        parts = []
        targets = []
        for trial, description in self.trials.items():
            if description['role'] != role:
                continue
            times, tick = self.ticks(description['row'])
            counts, age, labels = self.neural(times, role != 'held' or held_events)
            ids = np.full(len(times), trial, dtype='i8')
            if labels is not None:
                assert labels.any(axis=1).all()
                targets.append({'trial': ids, 'issue_ms': times, 'event': labels})
            if not held_events:
                body = self.body(times)
                values = np.concatenate((counts, body), axis=-1)
                present = np.isfinite(values)
                assert values.shape == (len(times), 8, 54) and np.all(present[:, :, :49])
                parts.append({'trial': ids, 'issue_ms': times, 'tick': tick, 'age_bin': age,
                              'values': np.where(present, values, 0.).astype('f4'), 'present': present})
        join = lambda p: {k: np.concatenate([z[k] for z in p]) for k in p[0]} if p else {}
        return join(parts), join(targets)


def trial_weights(trials):
    _, idx, counts = np.unique(trials, return_inverse=True, return_counts=True)
    return 1.0 / (counts[idx] * len(counts))


def loss(p, labels, weight):
    return float(-weight @ np.log(np.sum(p * labels, axis=1)))


def time_bins(data):
    return np.minimum(data['tick'] // 2, 20)


def clock_model(data, labels, selected):
    weights = trial_weights(data['trial'][selected]) * selected.sum()
    credit = labels[selected] / labels[selected].sum(axis=1, keepdims=True)
    table = np.full((21, 50), .5, dtype='f8')
    np.add.at(table, time_bins(data)[selected], credit * weights[:, None])
    return table / table.sum(axis=1, keepdims=True)


def recent(data, table, strength):
    clock = table[time_bins(data)]
    conditional = clock[:, :-1] / (1. - clock[:, -1, None])
    counts = data['values'][:, :, :49].sum(axis=1) + strength * conditional
    prob = counts / counts.sum(axis=1, keepdims=True)
    return np.column_stack((prob * (1. - clock[:, -1, None]), clock[:, -1]))


def age_update(p, ages, coefs):
    new = softmax(np.log(p[:, :-1]) + coefs[ages], axis=1)
    return np.column_stack((new * (1. - p[:, -1, None]), p[:, -1]))


def age_fit(data, labels, selected, prior, penalty):
    selected = selected & ~labels[:, -1]
    ages = data['age_bin'][selected]
    logp = np.log(prior[selected, :-1])
    event = labels[selected, :-1]
    weight = trial_weights(data['trial'][selected])

    def objective(coefs):
        p = softmax(logp + coefs[ages], axis=1)
        valid = event * p
        mass = valid.sum(axis=1)
        grad = weight[:, None] * (p - valid / mass[:, None])
        return -weight @ np.log(mass) + .5 * penalty * (coefs @ coefs), np.bincount(ages.ravel(), weights=grad.ravel(), minlength=9) + penalty * coefs

    fit = minimize(objective, np.zeros(9), jac=True, method='L-BFGS-B', options={'maxiter': 200, 'ftol': 1e-12})
    assert fit.success and np.isfinite(fit.x).all(), fit.message
    return fit.x


def fit_regime(inputs, outcomes, regime):
    train, config = inputs['fit'], inputs['config']
    fit, tune = allowed(train, regime), allowed(config, regime)
    y, yval = outcomes['fit'], outcomes['config'][tune]
    table = clock_model(train, y, fit)
    wval = trial_weights(config['trial'][tune])
    strengths = [loss(recent(config, table, s)[tune], yval, wval) for s in STRENGTHS]
    strength = STRENGTHS[int(np.argmin(strengths))]
    count = {role: recent(data, table, strength) for role, data in inputs.items()}
    fits = [age_fit(train, y, fit, count['fit'], penalty) for penalty in PENALTIES]
    choices = [loss(age_update(count['config'][tune], config['age_bin'][tune], c), yval, wval) for c in fits]
    selected = int(np.argmin(choices))
    penalty, coefs = PENALTIES[selected], fits[selected]
    bank = {role: {'clock_prior': table[time_bins(data)].copy(), 'count_prior': count[role],
                   'probability': age_update(count[role], data['age_bin'], coefs)} for role, data in inputs.items()}
    ids = np.unique(train['trial'][fit])
    folds = []
    for fold in range(5):
        test = np.isin(train['trial'], ids[fold::5])
        train_fold = fit & ~test
        model = clock_model(train, y, train_fold)
        past = recent(train, model, strength)
        cf = age_fit(train, y, train_fold, past, penalty)
        bank['fit']['clock_prior'][test] = model[time_bins(train)[test]]
        bank['fit']['count_prior'][test] = past[test]
        bank['fit']['probability'][test] = age_update(past[test], train['age_bin'][test], cf)
        folds.append({'excluded_trials': ids[fold::5].tolist(), 'clock': model.tolist(), 'age_coefficients': cf.tolist()})
    parameters = {'clock': table.tolist(), 'strength': strength, 'strength_config_losses': strengths,
                  'age_penalty': penalty, 'age_config_losses': choices, 'age_coefficients': coefs.tolist(),
                  'out_of_fold': folds, 'fit_trials': ids.tolist(), 'config_trials': np.unique(config['trial'][tune]).tolist()}
    return bank, parameters


def linear_features(values, parts):
    components = []
    for key in parts:
        x = values[:, :, PARTS[key]].astype('f8')
        if key == 'neural':
            components.extend((np.sqrt(x[:, -1]), np.sqrt(x[:, :-1].sum(axis=1))))
        else:
            components.extend((x[:, -1], x[:, -1] - x[:, -2], x[:, -1] - x[:, -5]))
    return np.column_stack(components)


def scale_fit(x, weights):
    center = np.average(x, axis=0, weights=weights)
    scale = np.sqrt(np.average((x - center) ** 2, axis=0, weights=weights))
    scale[scale < 1e-7] = 1.
    return center, scale


def combine(prior, logits):
    conditional = softmax(np.log(prior[:, :-1]) + logits, axis=1)
    return np.column_stack((conditional * (1. - prior[:, -1, None]), prior[:, -1]))


def train_linear(x, prior, y, weights, penalty):
    event = y[:, :-1]
    keep = np.any(event, axis=1)
    weight = weights[keep] / weights[keep].sum()
    x, event, logp = x[keep], event[keep], np.log(prior[keep, :-1])
    shape = (x.shape[1], event.shape[1])

    def objective(raw):
        w = raw.reshape(shape)
        p = softmax(logp + x @ w, axis=1)
        valid = p * event
        mass = valid.sum(axis=1)
        diff = weight[:, None] * (p - valid / mass[:, None])
        return -weight @ np.log(mass) + .5 * penalty * (raw @ raw), (x.T @ diff + penalty * w).ravel()

    result = minimize(objective, np.zeros(np.prod(shape)), jac=True, method='L-BFGS-B',
                      options={'ftol': 1e-10, 'gtol': 1e-6, 'maxiter': 1000, 'maxcor': 12})
    assert result.success and np.isfinite(result.x).all(), (result.message, result.nit, np.linalg.norm(result.jac, ord=np.inf))
    return result.x.reshape(shape), int(result.nit)


def fit_head(fit, config, priors, columns):
    w, v = (trial_weights(part['trial']) for part in (fit, config))
    x = linear_features(fit['values'], columns)
    center, scale = scale_fit(x, w)
    x = np.column_stack(((x - center) / scale, np.ones(len(x))))
    z = (linear_features(config['values'], columns) - center) / scale
    z = np.column_stack((z, np.ones(len(z))))
    selected = np.zeros((x.shape[1], 49))
    reference = priors['config']['probability']
    minimum = loss(reference, config['event'], v)
    for penalty in (.003, .03, .3):
        weights, _ = train_linear(x, priors['fit']['probability'], fit['event'], w, penalty)
        value = loss(combine(reference, z @ weights), config['event'], v)
        if value < minimum:
            minimum, selected = value, weights
    return {'center': center.tolist(), 'scale': scale.tolist(), 'weights': selected.tolist()}


def train(recording):
    inputs, outcomes = {}, {}
    for role in ('fit', 'config'):
        data, target = recording.make(role)
        data['event'] = target['event']
        inputs[role], outcomes[role] = data, target['event']
    priors, prior = fit_regime(inputs, outcomes, 'all')
    heads = {name: fit_head(inputs['fit'], inputs['config'], priors, parts)
             for name, parts in (('neural', ('neural',)), ('neural_body', ('neural', 'hand', 'force')))}
    return {'schema_version': 1, 'name': 'Area 2 next-spike forecast', 'source_doi': '10.48324/dandi.000127/0.220113.0359',
            'asset_id': 'ded26b6c-418d-43f5-8a37-dfd072c2dbd4', 'unit_ids': recording.unit_ids.tolist(), 'bin_ms': 50,
            'history_ms': 400, 'target_ms': 50, 'age_bounds_ms': BOUNDS.tolist(), 'clock': prior['clock'],
            'count_strength': prior['strength'], 'age_coefficients': prior['age_coefficients'], 'heads': heads,
            'rights': {'project_code_and_coefficients': 'CC0-1.0', 'recording': 'CC-BY-4.0',
                       'credit': 'Felix Pei, Raeed Chowdhury, Lee E. Miller and Neural Latents Benchmark contributors.'}}


def history(recording, trial, tick):
    if trial is None:
        trial = next(k for k, row in recording.trials.items() if row['role'] == 'fit')
    if trial not in recording.trials:
        raise ValueError('Choose a trial ID from the labelled training or validation part of this recording.')
    times, ticks = recording.ticks(recording.trials[trial]['row'])
    where = np.flatnonzero(ticks == tick)
    if len(where) != 1:
        raise ValueError('That trial has no complete observation window for the requested tick.')
    issue = times[where[0]]
    first = (issue - 400) * NS_PER_MS
    stop = issue * NS_PER_MS
    spikes = []
    for low, high in recording.offsets:
        a = bisect_left(recording.spikes, (int(first) - 2) / NS_PER_S, int(low), int(high))
        b = bisect_left(recording.spikes, (int(stop) + 2) / NS_PER_S, a, int(high))
        stamps = nanoseconds(recording.spikes[a:b])
        kept = stamps[(stamps >= first) & (stamps < stop)]
        assert np.all(kept % NS_PER_MS == 0)
        spikes.append(((kept - stop) // NS_PER_MS).tolist())
    values = recording.body(np.array([issue]))[0].astype('f4')
    return {'schema_version': 1, 'tick': int(tick), 'unit_ids': recording.unit_ids.tolist(), 'spikes_ms': spikes,
            'hand_mm': values[:, :2].tolist(), 'force_n': values[:, 2:].tolist()}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('fit', 'extract'))
    parser.add_argument('recording', type=Path)
    parser.add_argument('output', type=Path, help='A new JSON file')
    parser.add_argument('--trial-id', type=int, help='Defaults to the first fitting trial for extract')
    parser.add_argument('--tick', type=int, default=0, help='50 ms steps since the first issue for extract')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output file.')
    with args.recording.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != EXPECTED:
            parser.error('The recording differs from the documented DANDI asset.')
    with h5py.File(args.recording, 'r') as stream:
        recorder = Recording(stream)
        value = train(recorder) if args.mode == 'fit' else history(recorder, args.trial_id, args.tick)
    with args.output.open('x') as output:
        json.dump(value, output, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        output.write('\n')


if __name__ == '__main__':
    main()

"""Predict the next recorded Area 2 unit from up to 400 ms of earlier observations."""

from argparse import ArgumentParser
from bisect import bisect_left, bisect_right
import json
import math
from pathlib import Path


def body(rows, width, name):
    if not isinstance(rows, list) or len(rows) != 8 or any(
        not isinstance(row, list) or len(row) != width or any(type(v) not in (float, int) or not math.isfinite(v) for v in row)
        for row in rows
    ):
        raise ValueError(f'{name} needs eight rows of {width} finite numbers.')
    return list(rows[-1]) + [a-b for row in (rows[-2], rows[-5]) for a,b in zip(rows[-1], row)]


def predict(model, sample, include_body=True):
    ids = model['unit_ids']
    if model['schema_version'] != 1 or len(ids) != 49 or sample['schema_version'] != 1:
        raise ValueError('Unsupported model or input format.')
    tick = sample['tick']
    if type(tick) is not int or tick < 0:
        raise ValueError('tick must be a non-negative whole number.')
    given, spikes = sample['unit_ids'], sample['spikes_ms']
    if len(given) != 49 or len(spikes) != 49 or set(given) != set(ids) or any(type(k) is not int for k in given):
        raise ValueError('Expected one spike history for each of the 49 distinct source unit identifiers.')
    by_id = dict(zip(given, spikes))
    base = model['clock'][min(tick // 2, 20)]
    silence = base[-1]
    recent, old, neural = [], [], []
    for channel, p in zip(ids, base):
        times = by_id[channel]
        if not isinstance(times, list) or any(type(t) is not int or not -400 <= t < 0 for t in times) or times != sorted(times):
            raise ValueError('Spike times must be sorted integer milliseconds from -400 through -1.')
        older = bisect_left(times, -50)
        old.append(math.sqrt(older))
        recent.append(math.sqrt(len(times)-older))
        age_bin = bisect_right(model['age_bounds_ms'], -times[-1] if times else math.inf)
        neural.append(math.log(len(times) + model['count_strength'] * p / (1 - silence)) + model['age_coefficients'][age_bin])
    values = recent + old
    if include_body:
        values += body(sample['hand_mm'], 2, 'Hand position') + body(sample['force_n'], 3, 'Handle force')
    head = model['heads']['neural_body' if include_body else 'neural']
    standardized = [(v-m)/s for v,m,s in zip(values, head['center'], head['scale'])] + [1.]
    logits = [offset + math.fsum(value * coef for value, coef in zip(standardized, column))
              for offset, column in zip(neural, zip(*head['weights']))]
    if not all(math.isfinite(v) for v in logits):
        raise ValueError('Input outside the numerical range of the predictor.')
    maximum = max(logits)
    mass = [math.exp(v - maximum) for v in logits]
    scale = (1. - silence) / math.fsum(mass)
    return {'unit_ids': ids, 'probability': [v * scale for v in mass], 'silence': silence}


def main():
    folder = Path(__file__).resolve().parent
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, default=folder/'model.json')
    parser.add_argument('--input', type=Path, default=folder/'example.json')
    parser.add_argument('--neural-only', action='store_true', help='Use only earlier spikes and elapsed trial time.')
    args = parser.parse_args()
    try:
        value = predict(json.loads(args.model.read_bytes()), json.loads(args.input.read_bytes()), not args.neural_only)
    except (OSError, ValueError, KeyError, OverflowError, TypeError) as exc:
        parser.exit(2, f'Forecast input error. {exc}\n')
    print(json.dumps(value, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()

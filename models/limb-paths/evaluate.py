"""Score the released compact forecast on the two reserved recording sets."""
import argparse
from pathlib import Path

import data
from fit import apply
from limb_forecast import load_model
from network import linear, primitives
import torch


def evaluate(folder, threads):
    data.DATA_DIR = folder.resolve()
    torch.set_num_threads(threads)
    model = load_model()
    results = {}
    for name, recording in zip(('way', 'cmu'), data.prepare('test'), strict=True):
        x = recording['x']
        forecasts = primitives(x)
        forecasts['linear_pooled'] = linear(x, recording['limb'], model.ridge.cpu().numpy())
        forecasts['attention_pooled'] = apply(model, recording)
        results[name] = data.summaries(recording, forecasts)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error('Thread count must be positive.')
    data.write(args.out, evaluate(args.data, args.threads))

"""Combine three hand forecasts using only errors whose target time has passed."""
import numpy as np


EXPERTS = ("carry", "ridge", "calibrated")


def fitted_weights(predictions, target):
    grid = np.array([[a, b, 20-a-b] for a in range(21) for b in range(21-a)], dtype="f8") / 20
    result = []
    for joint in range(15):
        candidates = predictions[:, joint].astype("f8") @ grid.T
        error = np.abs(candidates - target[:, joint, None]).mean(0)
        result.append(grid[np.argmin(error)])
    return .98 * np.asarray(result) + .02 / len(EXPERTS)


def past_costs(history, keys, predictions, memory):
    """One state per recording. A forecast at t−400 ms matures at t−100 ms."""
    decay = np.exp(-.2 / memory)
    costs = np.zeros((len(keys), 15, len(EXPERTS)), dtype="f8")
    if len(keys) < 3:
        return costs
    contiguous = np.all(keys[1:, :3] == keys[:-1, :3], axis=1) & (np.diff(keys[:, 3]) == 4)
    visible = history[:, :, 43].min(1) > .5
    usable = contiguous[1:] & contiguous[:-1] & visible[2:] & visible[1:-1] & visible[:-2]
    earlier_error = np.abs(predictions[:-2] - history[2:, 5, :15, None]).astype("f8")
    relative = earlier_error - earlier_error[:, :, :1]
    for i in np.flatnonzero(usable) + 2:
        costs[i] = decay * costs[i-1] + (1-decay) * relative[i-2]
    return costs


def combine(predictions, prior, costs=None, temperature=1, share=False):
    if costs is None:
        return np.einsum("njm,jm->nj", predictions, prior).astype("f4")
    relative = costs.mean(1, keepdims=True) if share else costs
    logits = np.log(prior)[None] - relative / temperature
    weights = np.exp(logits-logits.max(2,keepdims=True))
    weights /= weights.sum(2,keepdims=True)
    return np.sum(predictions * weights, axis=2).astype("f4")

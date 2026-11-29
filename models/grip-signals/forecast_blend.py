"""Predict the next muscle reading from the most recent observation and a fitted linear model."""
import argparse
import json
from pathlib import Path
import numpy as np
import torch
from forecast import forecast, load, read_history


def carry_forward(model, history, domain):
    offset = sum(model.sizes[:2])
    last = history[-1, offset:offset + model.sizes[2]].reshape(15, 3)
    expected = model.prior_muscle[domain, 12].detach().cpu().numpy()
    return np.where(last[:, 2] > 0, last[:, 0], expected)


def blended(model, history, domain, issue_ms):
    if issue_ms != 1200:
        raise ValueError("The blend was selected for observations ending at 1,200 ms")
    mode = "scalp-muscle" if domain == 0 else "all"
    estimate = np.maximum(0., forecast(model, history, domain, issue_ms, mode)["muscle"])
    return .75 * carry_forward(model,history,domain) + .25 * estimate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, help="A saved eight-bin Grasping Box or WAY observation")
    args = parser.parse_args()
    torch.set_num_threads(1)
    history, domain, issue = read_history(args.history)
    model = load("linear-pooled")
    values = blended(model, history, domain, issue)
    channels = list(range(13)) if domain == 0 else [0,13,14,5,10]
    carry = carry_forward(model, history, domain)[channels]
    linear = np.maximum(0., forecast(model, history, domain, issue, "muscle")["muscle"])[channels]
    print(json.dumps({"issue_ms": issue, "window_end_ms": issue+200,
                      "source_channel_indices": channels, "log_relative_rms": values[channels].tolist(),
                      "relative_rms": np.expm1(values[channels]).tolist(),
                      "comparison_log_relative_rms": {"last_reading": carry.tolist(), "linear_muscle_only": linear.tolist()}}, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()

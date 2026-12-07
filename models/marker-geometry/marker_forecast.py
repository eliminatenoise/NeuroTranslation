"""Forecast 53 optical markers from three timed observations."""

import argparse
import json
from pathlib import Path

import numpy as np


def rigid_projection(current, prediction, visible):
    weights = visible[..., None]
    count = visible.sum(axis=1)[:, None, None].clip(min=1)
    start = (current * weights).sum(axis=1, keepdims=True) / count
    end = (prediction * weights).sum(axis=1, keepdims=True) / count
    before = (current - start) * weights
    after = (prediction - end) * weights
    left, singular, right = np.linalg.svd(before.swapaxes(1, 2) @ after)
    left[:, :, -1] *= np.where(np.linalg.det(left @ right) < 0, -1, 1)[:, None]
    rotated = (current - start) @ (left @ right) + end
    usable = (count[:, 0, 0] >= 3) & (singular[:, 1] > 1e-8) & (singular[:, 1] > 1e-3 * singular[:, 0])
    return np.where(visible[..., None] & usable[:, None, None], rotated, prediction)


class MarkerForecast:
    """Use a fitted time rule and the current shape of each visible marker group."""

    def __init__(self, specification):
        self.marker_order = tuple(specification["marker_order"])
        if len(set(self.marker_order)) != 53 or len(self.marker_order) != 53:
            raise ValueError("The model requires 53 distinct marker names.")
        if specification["history_seconds"] != [-0.1, -0.05, 0] or specification["forecast_seconds"] != 0.1:
            raise ValueError("The model requires samples at −100, −50 and 0 ms.")
        self.regions = []
        for region in specification["regions"]:
            indices = [self.marker_order.index(name) for name in region["markers"]]
            temporal = float(region["quadratic_fraction"])
            rigidity = float(region["shape_fraction"])
            if not (0 <= temporal <= 1 and 0 <= rigidity <= 1):
                raise ValueError("A forecast fraction falls outside zero to one.")
            self.regions.append((indices, temporal, rigidity))
        all_points = [index for group, _, _ in self.regions for index in group]
        if sorted(all_points) != list(range(53)):
            raise ValueError("The regions must partition the marker names.")

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_bytes()))

    def predict(self, positions, visible):
        """Accept arrays shaped (examples, 3, 53, 3) and (examples, 3, 53).

        Positions use metres and the marker order in the model file. The time
        axis runs from 100 ms ago to the issue time. The validity array records
        the markers measured at each time. Returned positions use the same
        coordinate frame. Read current_visible to identify usable markers.
        """
        points = np.asarray(positions, dtype=np.float32)
        present = np.asarray(visible)
        if points.ndim != 4 or points.shape[1:] != (3, 53, 3) or present.shape != points.shape[:-1] or present.dtype != bool:
            raise ValueError("Supply 53 XYZ markers at three times, with one boolean per observation.")
        present = present & np.isfinite(points).all(axis=-1)
        oldest, previous, current = np.moveaxis(np.where(present[..., None], points, 0), 1, 0)
        previous_visible = present[:, 1] & present[:, 2]
        velocity = np.where(previous_visible[..., None], current + 2 * (current - previous), current).astype(np.float64)
        current = current.astype(np.float64)
        gain = 3 * (current - 2 * previous.astype(np.float64) + oldest)
        quadratic = velocity + np.where(present.all(axis=1)[..., None], gain, 0)
        time_only = velocity.copy()
        geometry = velocity.copy()
        for indices, temporal, rigidity in self.regions:
            base = velocity[:, indices] + temporal * (quadratic[:, indices] - velocity[:, indices])
            time_only[:, indices] = base
            if rigidity:
                locked = rigid_projection(current[:, indices], base, present[:, 2, indices])
                base = base + rigidity * (locked - base)
            geometry[:, indices] = base
        return {"current_visible": present[:, 2], "hold": current, "velocity": velocity,
                "time_only": time_only, "geometry": geometry}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="NPZ with positions and visible arrays in the model's marker order")
    parser.add_argument("output", type=Path, help="New NPZ file with the four forecasts and the visibility mask")
    parser.add_argument("--model", type=Path, default=Path(__file__).with_name("MODEL.json"))
    args = parser.parse_args()
    model = MarkerForecast.load(args.model)
    with np.load(args.input, allow_pickle=False) as samples:
        result = model.predict(samples["positions"], samples["visible"])
    with args.output.open("xb") as stream:
        np.savez_compressed(stream, **result)


if __name__ == "__main__":
    main()

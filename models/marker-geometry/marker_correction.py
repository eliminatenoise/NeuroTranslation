"""Forecast with eight optical observations and the fitted region correction."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from marker_forecast import MarkerForecast


class MarkerCorrection:
    """Use eight readings 25 ms apart, ending at the issue time."""

    def __init__(self, path):
        config_path = Path(path)
        settings = json.loads(config_path.read_bytes())
        baseline = (config_path.parent / "MODEL.json").read_bytes()
        if sha256(baseline).hexdigest() != settings["geometry_sha256"]:
            raise ValueError("Use the MODEL.json file supplied with the correction.")
        self.geometry = MarkerForecast(json.loads(baseline))
        self.regions = []
        for region in settings["regions"]:
            points = [self.geometry.marker_order.index(name) for name in region["markers"]]
            weights = np.asarray(region["weights"], dtype=np.float64)
            radius = float(region["limit_m"])
            if weights.shape != (7,) or not np.isfinite(weights).all() or not np.isfinite(radius) or radius < 0:
                raise ValueError("Each region requires seven fitted weights and a finite motion limit.")
            self.regions.append((points, weights, radius))
        if sorted(index for points, _, _ in self.regions for index in points) != list(range(53)):
            raise ValueError("The region definitions must cover each marker once.")

    def predict(self, positions, visible):
        """Use arrays shaped (examples, 8, 53, 3) and (examples, 8, 53).

        Read the inputs in the marker order in MODEL.json. Position units are
        metres. The visibility mask marks the measurements available at each
        time. The output includes the geometry forecast and its correction.
        """
        measured = np.asarray(positions, dtype=np.float32)
        mask = np.asarray(visible)
        if measured.ndim != 4 or measured.shape[1:] != (8, 53, 3) or mask.shape != measured.shape[:-1] or mask.dtype != bool:
            raise ValueError("Supply 53 XYZ markers at eight times, with one boolean per observation.")
        mask = mask & np.isfinite(measured).all(axis=-1)
        positions = np.where(mask[..., None], measured, 0)
        baseline = self.geometry.predict(positions[:, (3, 5, 7)], mask[:, (3, 5, 7)])
        corrected = baseline["geometry"].copy()
        for indices, weights, radius in self.regions:
            common = mask[:, :, indices].all(axis=1)
            count = common.sum(axis=1)
            usable = count >= (1 if len(indices) == 1 else 3)
            centre = (positions[:, :, indices] * common[:, None, :, None]).sum(axis=2) / count.clip(min=1)[:, None, None]
            motion = (np.diff(centre, axis=1) * 4).astype(np.float32)
            move = (motion.astype(np.float64) * weights[None, :, None]).sum(axis=1)
            length = np.linalg.norm(move, axis=1).clip(min=1e-12)
            shift = move * (usable * np.minimum(1, radius / length))[:, None]
            corrected[:, indices] += shift[:, None] * mask[:, -1, indices, None]
        return baseline | {"ridge": corrected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="NPZ with eight positions and their visibility")
    parser.add_argument("output", type=Path, help="New NPZ file with the five forecasts and visibility")
    parser.add_argument("--model", type=Path, default=Path(__file__).with_name("CORRECTION.json"))
    args = parser.parse_args()
    model = MarkerCorrection(args.model)
    with np.load(args.input, allow_pickle=False) as observations:
        moves = model.predict(observations["positions"], observations["visible"])
    with args.output.open("xb") as stream:
        np.savez_compressed(stream, **moves)


if __name__ == "__main__":
    main()

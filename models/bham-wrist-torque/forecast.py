"""Forecast wrist torque from eight consecutive 50 ms measurements."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from torch import nn

HERE = Path(__file__).resolve().parent
CSV_COLUMNS = ("time_s", "position", "velocity", "torque_Nm")
LEADS_MS = (100, 300, 600)


class Predictor(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Linear(25, 40)
        self.positions = nn.Parameter(torch.zeros(8, 40))
        self.block = nn.TransformerEncoderLayer(
            40, 4, 80, dropout=0, activation="gelu", batch_first=True, norm_first=True)
        self.readout = nn.Sequential(nn.LayerNorm(40), nn.Linear(40, 3))

    def forward(self, inputs, passes):
        hidden = self.encoder(inputs) + self.positions
        for _ in range(passes):
            hidden = self.block(hidden)
        return self.readout(hidden[:, -1])


def read_history(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(CSV_COLUMNS):
            raise ValueError("Use the four column names in example.csv in the same order.")
        cells = [[float(row[name]) for name in CSV_COLUMNS] for row in reader]
    records = np.asarray(cells, dtype=np.float64)
    if records.shape != (8, 4) or not np.isfinite(records).all():
        raise ValueError("Provide eight rows of finite numbers.")
    if not np.allclose(np.diff(records[:, 0]), 0.05, rtol=0, atol=1.e-6):
        raise ValueError("Separate consecutive time_s entries by 0.050 seconds.")
    return records[:, 1:]


class WristTorqueForecast:
    """Load the full FP32 motion-and-torque weights."""

    def __init__(self, directory=HERE):
        directory = Path(directory)
        metadata = json.loads((directory / "checkpoint.json").read_text(encoding="utf-8"))
        weights = load_file(directory / "weights.safetensors", device="cpu")
        self.centre = weights["centre"].numpy()
        self.scale = weights["scale"].numpy()
        self.torque_scale = float(weights["torque_scale"])
        self.members = []
        for member in metadata["members"]:
            prefix = f"seed{member['seed']}."
            model = Predictor()
            model.load_state_dict({k.removeprefix(prefix): v for k, v in weights.items() if k.startswith(prefix)})
            self.members.append((model.eval(), member["passes"]))

    @torch.no_grad()
    def predict(self, readings):
        array = np.asarray(readings, dtype=np.float32)
        single = array.ndim == 2
        if single:
            array = array[None, ...]
        if array.ndim != 3 or array.shape[1:] != (8, 3) or not len(array) or not np.isfinite(array).all():
            raise ValueError("Provide eight rows of finite position, velocity and torque readings for each forecast.")
        position, velocity, torque = np.moveaxis(array, -1, 0)
        dp = np.diff(position, axis=1, prepend=position[:, :1])
        dt = np.diff(torque, axis=1, prepend=torque[:, :1])
        raw = np.stack((position, velocity, dp, torque, dt), axis=-1)
        with np.errstate(over="ignore"):
            normalized = ((raw - self.centre) / self.scale).clip(-12., 12.)
        if not np.isfinite(raw).all():
            raise ValueError("The change between readings exceeds the supported numerical range.")
        batch = torch.from_numpy(np.pad(normalized, ((0, 0), (0, 0), (0, 20))))
        members = [np.concatenate([model(rows, passes).numpy() for rows in batch.split(384)])
                   for model, passes in self.members]
        out = torque[:, -1, None] + np.mean(members, axis=0) * self.torque_scale
        if not np.isfinite(out).all():
            raise ValueError("The forecast exceeds the supported numerical range.")
        return out[0] if single else out


def cpu_threads():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.use_deterministic_algorithms(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, nargs="?", default=HERE / "example.csv")
    args = parser.parse_args()
    cpu_threads()
    try:
        current = read_history(args.history)
        prediction = WristTorqueForecast().predict(current)
    except (ValueError, KeyError, TypeError, OSError) as failure:
        parser.exit(2, f"{failure}\n")
    print(json.dumps({"horizon_ms": LEADS_MS, "forecast_Nm": prediction.tolist(),
                      "repeat_latest_Nm": [float(current[-1, 2])] * 3}, indent=2))


if __name__ == "__main__":
    main()

"""Forecast five glove angles 300 milliseconds ahead from one short history."""

import argparse
import json
from pathlib import Path

import numpy as np
from safetensors.torch import load_file
import torch
from torch import nn

HERE = Path(__file__).resolve().parent
CHANNELS = (2, 5, 7, 10, 13)
MODES = ("pose", "pose-emg")


class MovementModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Linear(17, 40)
        self.positions = nn.Parameter(torch.zeros(8, 40))
        self.block = nn.TransformerEncoderLayer(
            40, 4, 80, dropout=0, activation="gelu", batch_first=True, norm_first=True)
        self.readout = nn.Sequential(nn.LayerNorm(40), nn.Linear(40, 5))

    def forward(self, values, passes):
        hidden = self.encoder(values) + self.positions
        for _ in range(passes):
            hidden = self.block(hidden)
        return self.readout(hidden[:, -1])


def history(values, channels, name):
    array = np.asarray(values, dtype=np.float64)
    single = array.ndim == 2
    if single:
        array = array[None, ...]
    if array.ndim != 3 or array.shape[1:] != (8, channels) or not len(array):
        raise ValueError(f"{name} needs eight rows and {channels} channels per sample.")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must contain finite numbers.")
    return array, single


class HandForecast:
    """Forecast a batch of aligned glove histories with one of the two checkpoints."""

    def __init__(self, mode="pose", model_directory=HERE):
        if mode not in MODES:
            raise ValueError("Use pose or pose-emg.")
        self.mode = mode
        directory = Path(model_directory)
        metadata = json.loads((directory / "checkpoint.json").read_text(encoding="utf-8"))
        state = load_file(directory / "weights.safetensors", device="cpu")
        self.centre = state[f"{mode}.centre"].numpy()
        self.scale = state[f"{mode}.scale"].numpy()
        self.models = []
        for revision in metadata["models"][mode]:
            prefix = f"{mode}.{revision['seed']}."
            model = MovementModel()
            model.load_state_dict({name.removeprefix(prefix): tensor for name, tensor in state.items()
                                   if name.startswith(prefix)})
            self.models.append((model.eval(), revision["passes"]))

    @torch.inference_mode()
    def predict(self, angles_deg, emg_rms_microvolts=None):
        angles, single = history(angles_deg, 5, "Glove angles")
        angles = angles.astype(np.float32)
        if not np.isfinite(angles).all():
            raise ValueError("Glove angles must fit into single-precision numbers.")
        if self.mode == "pose-emg":
            muscles, _ = history(emg_rms_microvolts, 12, "Muscle readings")
            if len(muscles) != len(angles) or (muscles < 0).any():
                raise ValueError("Provide matching muscle histories with nonnegative RMS values.")
            features = np.concatenate((angles, np.log1p(muscles).astype(np.float32)), axis=2)
        else:
            features = np.pad(angles, ((0, 0), (0, 0), (0, 12)))
        features = np.clip((features - self.centre) / self.scale, -12, 12)
        if self.mode == "pose":
            features[..., 5:] = 0
        values = torch.from_numpy(features)
        changes = [np.concatenate([model(batch, passes).numpy() for batch in values.split(384)])
                   for model, passes in self.models]
        prediction = angles[:, -1] + np.stack(changes).mean(axis=0)
        return prediction[0] if single else prediction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=HERE / "example.json",
                        help="JSON with angles_deg and, for pose-emg, emg_rms_microvolts.")
    parser.add_argument("--mode", choices=MODES, default="pose")
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    try:
        sample = json.loads(args.file.read_text(encoding="utf-8"))
        prediction = HandForecast(args.mode).predict(sample["angles_deg"], sample.get("emg_rms_microvolts"))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps({"lead_ms": 300, "glove_channels": CHANNELS, "mode": args.mode,
                      "predicted_angles_deg": prediction.tolist()}, indent=2))


if __name__ == "__main__":
    main()

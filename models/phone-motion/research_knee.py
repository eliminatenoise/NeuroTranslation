"""Run the original recurrent Research Edition with the movement-specific camera weights."""

import argparse
from hashlib import file_digest
from pathlib import Path
import json
import sys

import numpy as np
from safetensors.torch import load_file
import torch
from torch import nn
from torch.nn import functional as F

from predict import HERE, controls, parse_input


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


class ResearchKnee:
    def __init__(self, joint, base, extension, updated=True, threads=4):
        self.config = json.loads((extension / "research.json").read_bytes())
        if digest(joint / "MODEL.json") != self.config["starting_joint_manifest"]:
            raise ValueError("The joint Research Edition has a different model manifest.")
        sys.path.insert(0, str(joint.resolve()))
        from research import ResearchBackbone
        manifest = json.loads((joint / "MODEL.json").read_bytes())
        self.net = ResearchBackbone(joint, base, manifest, threads)
        self.camera = nn.Linear(64, 96, bias=False)
        prior = manifest["research"]["methods"]["native"]["state"]
        if digest(joint / prior) != self.config["starting_joint_parameters"]:
            raise ValueError("The original movement-specific recurrent weights have changed.")
        with torch.no_grad():
            for k, v in load_file(str(joint / prior)).items():
                self.net._copy(k, v)
            start = extension / "camera-start.safetensors"
            if digest(start) != self.config["camera_start_sha256"]:
                raise ValueError("Initial camera input weights have changed.")
            self.camera.load_state_dict(load_file(str(start)))
            if updated:
                file = extension / "camera-recurrent.safetensors"
                if digest(file) != self.config["updated_sha256"]:
                    raise ValueError("The fitted recurrent extension has changed.")
                state = load_file(str(file))
                self.camera.weight.copy_(state.pop("knee_camera.weight"))
                for k, v in state.items():
                    self.net._copy(k, v)
        head = joint / manifest["research"]["methods"]["native"]["head"]
        if digest(head) != self.config["projection_source_sha256"]:
            raise ValueError("The source projection differs from the released model.")
        self.projection = load_file(str(head))["project.weight"][:12].float()
        self.coef = self.config["adapted_coefficients" if updated else "starting_coefficients"]
        self.spec = json.loads((HERE / "MODEL.json").read_bytes())

    def context(self, tokens):
        net = self.net
        evidence = net.bridge.output(torch.tanh(self.camera(tokens)))
        age = torch.as_tensor(np.log1p((10 + np.arange(14, -1, -2)) / 30 / .02), dtype=tokens.dtype)
        x = evidence + net.base.time_projection(age[:, None])[None]
        q = net.base.query.expand(len(x), -1, -1)
        h = torch.cat((x, q), dim=1)
        e = torch.cat((evidence, torch.zeros_like(q)), dim=1)
        observed = torch.ones(h.shape[:2], dtype=torch.bool)
        observed[:, -1] = False
        z = net.base.backbone(h, e, observed, passes=self.config["passes"]).last_hidden_state[:, -1].float()
        return torch.tanh(F.linear(F.layer_norm(z, (z.shape[-1],)), self.projection))

    @torch.inference_mode()
    def predict(self, raw):
        _, recent, phase = parse_input(raw)
        context = raw["native_context"]
        if not isinstance(raw.get("issue_frame"), int) or not isinstance(context.get("frame"), int) or context["frame"] > raw["issue_frame"]:
            raise ValueError("The episode context must precede or coincide with the issue.")
        token = np.asarray(context["tokens"], dtype=np.float32)
        if token.shape != (8, 64) or not np.isfinite(token).all():
            raise ValueError("Supply an earlier eight-row camera context in native_context.")
        z = self.context(torch.from_numpy(token[None]))[0].numpy()
        b = controls(recent, phase, self.spec)
        a = np.r_[1, b[1:] / 50, recent[[0,3,7,15]] / 50, phase[1] / 50, phase[2]].clip(-6,6).astype(np.float32)
        design = np.r_[a, (a[:,None] * z[None,:]).ravel()]
        return float(b[3] + 50 * np.clip(design @ self.coef, -3, 3))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--joint", type=Path, required=True, help="Extracted NeuroTranslate-Joint-Research folder.")
    p.add_argument("--base", type=Path, required=True, help="Original publisher Research Edition folder.")
    p.add_argument("--extension", type=Path, required=True, help="Extracted camera recurrent extension.")
    p.add_argument("--earlier-weights", action="store_true")
    args = p.parse_args()
    net = ResearchKnee(args.joint.resolve(), args.base.resolve(), args.extension.resolve(), not args.earlier_weights)
    result = net.predict(json.loads(args.input.read_bytes()))
    print(json.dumps({"forecast_mm": result, "passes": net.config["passes"], "horizon_seconds":4/30}))

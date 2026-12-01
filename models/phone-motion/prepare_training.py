"""Prepare the original fitting and validation participants from the two motion archives."""

import argparse
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import numpy as np

from preprocess import ACTION, VIEWS, align, inputs, read_phone, read_optical

HERE = Path(__file__).resolve().parent


def member_map(archive, suffix):
    files = {}
    for n in archive.namelist():
        p = PurePosixPath(n)
        if p.suffix.lower() != suffix:
            continue
        person = int(p.parts[1])
        view = p.parts[2] if suffix == ".csv" else "markers"
        key = (person, p.stem, view)
        if key in files:
            raise ValueError("Duplicate recording identity.")
        files[key] = n
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--camera-zip", type=Path, required=True)
    p.add_argument("--marker-zip", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    spec = json.loads((HERE / "MODEL.json").read_text())
    with ZipFile(args.camera_zip) as cam, ZipFile(args.marker_zip) as lab:
        phones, markers = member_map(cam, ".csv"), member_map(lab, ".trc")
        counts = {}
        for split in ("fit", "development"):
            values = {k: [] for k in ("tokens", "physical", "target_mm", "ids")}
            for (person, action, _), member in sorted(markers.items()):
                if person not in spec["participants"][split]:
                    continue
                reference, _rate = read_optical(lab, member)
                for vi, view in enumerate(VIEWS):
                    camera = read_phone(cam, phones[person, action, view])
                    clock = align(camera[:, :, 1].astype(float), reference[:, :, 1].astype(float))
                    if not clock["eligible"]:
                        continue
                    lag = clock["lag"]
                    for knee in (0, 1):
                        sample = inputs(camera, reference[:34*30,:,1], {"view": view,"lag":lag}, knee)
                        if sample is None:
                            continue
                        frame, token, recent, replay, _cal = sample
                        q = frame + lag
                        y = np.full(len(q), np.nan)
                        good = (q >= 0) & (q + 4 < len(reference))
                        mm = reference[:, 8 + knee, 1].astype(float)
                        y[good] = mm[q[good] + 4] - mm[q[good]]
                        controls = np.stack((np.zeros(len(q)), recent[:, 3], recent @ spec["ridge"], replay[:, 0]), axis=1)
                        ident = np.array((person, ACTION.index(action), vi, knee))
                        ids = np.column_stack((np.broadcast_to(ident, (len(q), 4)), frame))
                        for k, v in (("tokens", token),("physical", controls.astype(np.float32)),("target_mm", y),("ids",ids)):
                            values[k].append(v)
            out = args.out / f"{split}.npz"
            tmp = out.with_suffix(".tmp")
            with tmp.open("wb") as f:
                np.savez_compressed(f, **{k: np.concatenate(v) for k, v in values.items()})
            tmp.replace(out)
            counts[split] = sum(len(a) for a in values["ids"])
            print(split, counts[split], flush=True)
    (args.out / "PREPARED.json").write_text(json.dumps(counts, indent=2) + "\n")


if __name__ == "__main__":
    main()

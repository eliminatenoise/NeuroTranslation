"""Save one public grip history for the recurrent checkpoint's run_update.py command."""
import argparse
import json
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("viewer", type=Path, help="The directory containing examples.json and inputs.bin")
    parser.add_argument("grip", choices=["PG", "UG", "WH"], help="Thumb and index, thumb and ring, or whole hand")
    parser.add_argument("output", type=Path, help="New .npz file")
    args = parser.parse_args()
    data = json.loads((args.viewer / "examples.json").read_text())
    trials = data["trials"]
    shape = tuple(data["shape"])
    if shape != (len(trials), 56, 396):
        parser.error("Unexpected recording format")
    codes = [row["code"] for row in trials]
    if codes.count(args.grip) != 1 or args.output.suffix != ".npz":
        parser.error("Use a listed grip and an .npz output filename")
    source = np.fromfile(args.viewer / "inputs.bin", dtype="<f4").reshape(shape)
    history = source[codes.index(args.grip), 24:32]
    if not np.isfinite(history).all():
        parser.error("The selected observations contain an invalid value")
    with args.output.open("xb") as file:
        np.savez(file, observations=history, domain=np.int64(0), issue_ms=np.int64(1200))


if __name__ == "__main__":
    main()

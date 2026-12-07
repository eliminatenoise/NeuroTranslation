"""Write a small invented recording for the marker forecast command."""

import argparse
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New example NPZ file")
    parser.add_argument("--observations", type=int, choices=(3, 8), default=3)
    args = parser.parse_args()
    generator = np.random.default_rng(7315)
    start = generator.uniform(-0.2, 0.2, (53, 3)).astype(np.float32)
    step = 0.05 if args.observations == 3 else 0.025
    displacement = np.array([step, 0, 0], dtype=np.float32)
    positions = np.stack([start - index * displacement for index in range(args.observations - 1, -1, -1)])[None]
    visible = np.ones((1, args.observations, 53), dtype=bool)
    with args.output.open("xb") as stream:
        np.savez_compressed(stream, positions=positions, visible=visible)


if __name__ == "__main__":
    main()

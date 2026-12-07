"""Write a small invented recording for the marker forecast command."""

import argparse
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New example NPZ file")
    args = parser.parse_args()
    generator = np.random.default_rng(7315)
    start = generator.uniform(-0.2, 0.2, (53, 3)).astype(np.float32)
    displacement = np.array([0.05, 0, 0], dtype=np.float32)
    positions = np.stack((start - 2 * displacement, start - displacement, start))[None]
    visible = np.ones((1, 3, 53), dtype=bool)
    with args.output.open("xb") as stream:
        np.savez_compressed(stream, positions=positions, visible=visible)


if __name__ == "__main__":
    main()

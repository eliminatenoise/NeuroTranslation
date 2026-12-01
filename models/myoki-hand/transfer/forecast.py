"""Forecast finger angles from 100 milliseconds of recent motion."""

import argparse
import json
import math
from pathlib import Path

GLOVE = ("ThumbMPJ", "IndexMPJ", "MiddleMPJ", "RingMIJ", "PinkieMPJ")
OPTICAL = ("RIndexJ1Proj_Y", "RThirdJ1Proj_Y", "RRingJ1Proj_Y", "RPinkieJ1Proj_Y")
CHANNELS = {"glove-five": GLOVE, "glove-four": GLOVE[1:], "vicon-four": OPTICAL}
DAMPING = {"glove-five": 1., "glove-four": 1., "vicon-four": .5}


def forecast(angles_deg, instrument, method="trend"):
    """Read eight rows spaced 50 ms apart, finishing at the issue time."""
    count = len(CHANNELS[instrument])
    if len(angles_deg) != 8 or any(len(row) != count for row in angles_deg):
        raise ValueError(f"Use eight rows of {count} angles for {instrument}.")
    values = [[float(value) for value in row] for row in angles_deg]
    if any(not math.isfinite(value) for row in values for value in row):
        raise ValueError("Enter finite angles in degrees.")
    if method == "hold":
        return values[-1]
    if method != "trend":
        raise ValueError("Choose trend or hold.")
    weight = DAMPING[instrument]
    result = [now + weight * (3 * (now - past)) for now, past in zip(values[-1], values[-3], strict=True)]
    if any(not math.isfinite(value) for value in result):
        raise ValueError("The supplied angles exceed the range of the forecast calculation.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="JSON with an angles_deg array.")
    parser.add_argument("--instrument", choices=CHANNELS, required=True)
    parser.add_argument("--method", choices=("trend", "hold"), default="trend")
    args = parser.parse_args()
    try:
        source = json.loads(args.file.read_text(encoding="utf-8"))
        predicted = forecast(source["angles_deg"], args.instrument, args.method)
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as problem:
        parser.exit(2, f"{problem}\n")
    print(json.dumps({"lead_ms": 300, "instrument": args.instrument, "method": args.method,
                      "channels": CHANNELS[args.instrument], "predicted_angles_deg": predicted}, indent=2))


if __name__ == "__main__":
    main()

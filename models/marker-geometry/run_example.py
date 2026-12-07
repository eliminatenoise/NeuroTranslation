"""Run the supplied marker example in a new results folder."""

import importlib.util
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp

HERE = Path(__file__).resolve().parent


def main():
    if importlib.util.find_spec("numpy") is None:
        raise SystemExit("Install NumPy with python -m pip install numpy.")
    results = Path(mkdtemp(prefix="marker-example-", dir=HERE))
    input_path, output_path = results / "example.npz", results / "forecast.npz"
    subprocess.run([sys.executable, str(HERE / "make_example.py"), str(input_path)], check=True)
    subprocess.run([sys.executable, str(HERE / "marker_forecast.py"), str(input_path), str(output_path)], check=True)
    history_path, correction_path = results / "eight.npz", results / "eight-forecast.npz"
    subprocess.run([sys.executable, str(HERE / "make_example.py"), str(history_path), "--observations", "8"], check=True)
    subprocess.run([sys.executable, str(HERE / "marker_correction.py"), str(history_path), str(correction_path)], check=True)
    print(f"Saved both example recordings and their forecasts to {results}.")


if __name__ == "__main__":
    main()

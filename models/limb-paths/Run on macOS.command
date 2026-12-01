#!/bin/sh
cd "$(dirname "$0")" || exit 1
python3 forecast.py example.json --out forecast.json && printf "%s\n" "Forecast saved to forecast.json"

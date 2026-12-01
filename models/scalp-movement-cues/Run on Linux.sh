#!/bin/sh
cd "$(dirname "$0")" || exit 1
exec python3 classify.py example.npz --out cue-forecast.json

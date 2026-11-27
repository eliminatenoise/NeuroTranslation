#!/usr/bin/env bash
# Build the physics-source track environments A, B, C, D, T from pinned requirement files.
# Usage: build_envs.sh <requirements dir> <venv root> <python 3.12 interpreter>
set -euo pipefail
REQ="$1"; ROOT="$2"; PY="$3"
for E in A B C D T; do
  V="$ROOT/env-$E"
  if [ -e "$V/.built" ]; then echo "env-$E already built"; continue; fi
  rm -rf -- "$V"
  uv venv --python "$PY" "$V"
  if [ "$E" = T ]; then
    uv pip install --python "$V/bin/python" --index-url https://download.pytorch.org/whl/cpu "torch==2.14.1+cpu"
  fi
  uv pip install --python "$V/bin/python" -r "$REQ/requirements-$E.txt"
  uv pip freeze --python "$V/bin/python" > "$REQ/freeze-$E.txt"
  touch "$V/.built"
  echo "env-$E built"
done
echo ALL-ENVS-DONE

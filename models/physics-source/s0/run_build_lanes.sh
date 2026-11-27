#!/usr/bin/env bash
# Build and check every body of the ALLOCATION.json table on single-thread lanes pinned to CPUs 16..(16+N-1).
# Usage: run_build_lanes.sh <env-B python> <ALLOCATION.json> <out dir> <n lanes>
set -euo pipefail
PY="$1"; ALLOC="$2"; OUT="$3"; N="$4"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p -- "$OUT"
pids=()
for ((L=0; L<N; L++)); do
  CPU=$((16 + L))
  OMP_NUM_THREADS=1 MUJOCO_GL=disable taskset -c "$CPU" "$PY" -I "$HERE/build_bodies.py" "$ALLOC" "$L" "$N" 0 1023 \
    "$OUT/lane-$(printf %02d "$L").jsonl" > "$OUT/lane-$(printf %02d "$L").log" 2>&1 &
  pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "ALL-LANES-DONE rc=$rc"

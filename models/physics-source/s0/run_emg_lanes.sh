#!/bin/bash
# Run the lines of a job file on single-thread lanes pinned to the given CPUs (S0 part 0d, environment T).
# Usage: run_emg_lanes.sh <python> <job file> <log dir> <cpu list, comma-separated>
set -u
PY="$1"; JOBS="$2"; LOG="$3"; CPUS="$4"
HERE="$(cd "$(dirname "$0")" && pwd)"
IFS=',' read -r -a CPU <<< "$CPUS"
N=${#CPU[@]}
mkdir -p "$LOG"
date -u +%FT%TZ > "$LOG/STARTED.txt"
for ((i = 0; i < N; i++)); do
  (
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    j=0
    while IFS= read -r line; do
      if (( j % N == i )) && [ -n "$line" ]; then
        # shellcheck disable=SC2086
        taskset -c "${CPU[$i]}" "$PY" -I "$HERE/emg_part0d.py" $line >> "$LOG/lane-$i.log" 2>&1 || echo "FAILED: $line" >> "$LOG/lane-$i.log"
      fi
      j=$((j + 1))
    done < "$JOBS"
    echo done > "$LOG/lane-$i.done"
  ) &
done
wait
date -u +%FT%TZ > "$LOG/FINISHED.txt"

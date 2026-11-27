#!/usr/bin/env bash
# Run one single-thread command on a free CPU slot of the shared slot folder (flock on cpu-NN.lock, the walking-scale
# lanes.py convention), pinned with taskset. Usage: slot_run.sh "<cpu list>" <command> [args...]
# Waits (polling every 5 s) while every listed slot is held. Exit code 75 from flock means "slot held".
set -u
: "${NS_CPU_SLOTS:?set NS_CPU_SLOTS to the shared slot folder}"
cpus=$1; shift
while true; do
  for c in $cpus; do
    f=$(printf '%s/cpu-%02d.lock' "$NS_CPU_SLOTS" "$c")
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
      flock -n -E 75 "$f" taskset -c "$c" "$@"
    rc=$?
    if [ "$rc" -ne 75 ]; then exit "$rc"; fi
  done
  sleep 5
done

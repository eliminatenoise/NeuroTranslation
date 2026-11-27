"""Hold the shared CPU-slot locks (walking-scale lanes.py convention: flock on NS_CPU_SLOTS/cpu-NN.lock) of a list of
CPUs for the life of one command, which receives the CPU list as its last argument. Refuses if any slot is held.
Usage: python -I slots_hold.py <cpu list e.g. 19-23,25-31> <command> [args...]"""
import fcntl
import os
import subprocess
import sys
import time

cpus = []
for part in sys.argv[1].split(','):
    a, _, b = part.partition('-')
    cpus += list(range(int(a), int(b or a) + 1))
assert all(16 <= c <= 31 for c in cpus) and len(cpus) <= 16
d = os.environ['NS_CPU_SLOTS']
handles = []
for c in cpus:
    h = open(os.path.join(d, f'cpu-{c:02d}.lock'), 'a+')
    try:
        fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(f'slot {c} is held')
    h.seek(0)
    h.truncate()
    h.write(f'{os.getpid()} {time.time():.0f} physics-source\n')
    h.flush()
    handles.append(h)
env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', NUMBA_NUM_THREADS='1')
rc = subprocess.call(['taskset', '-c', sys.argv[1]] + sys.argv[2:] + [sys.argv[1]], env=env)
sys.exit(rc)

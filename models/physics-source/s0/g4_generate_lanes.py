"""Start one single-thread lane of a command per CPU and wait for all of them. Meant to run under slots_hold.py, which
holds the shared CPU-slot locks of the CPUs and passes the CPU list as the last argument. Each lane gets the lane number
and the number of lanes in place of the words LANE and LANES of the command, is pinned to its CPU with taskset, and
writes to <log dir>/lane-<n>.log. The pids of the lanes are written to <log dir>/PIDS so that only these are stopped.

Usage: python -I slots_hold.py <cpu list> python -I g4_generate_lanes.py <log dir> <command with LANE and LANES> ...
"""
import os
import subprocess
import sys
from pathlib import Path


def cpu_list(text):
    cpus = []
    for part in text.split(','):
        a, _, b = part.partition('-')
        cpus += list(range(int(a), int(b or a) + 1))
    return cpus


def main(log_dir, cmd, cpus):
    log = Path(log_dir)
    log.mkdir(parents=True, exist_ok=True)
    procs = []
    for n, c in enumerate(cpus):
        args = ['taskset', '-c', str(c)] + [str(n) if x == 'LANE' else str(len(cpus)) if x == 'LANES' else x for x in cmd]
        procs.append(subprocess.Popen(args, stdout=open(log / f'lane-{n}.log', 'a'), stderr=subprocess.STDOUT))
    (log / 'PIDS').write_text(' '.join(str(p.pid) for p in procs) + f' launcher {os.getpid()}\n')
    rcs = [p.wait() for p in procs]
    print('lane exit codes', rcs, flush=True)
    sys.exit(max(abs(r) for r in rcs))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:-1], cpu_list(sys.argv[-1]))

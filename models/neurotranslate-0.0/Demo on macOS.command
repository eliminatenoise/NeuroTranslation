#!/bin/sh
set -eu
root=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
python=$(command -v python3 || command -v python || :)
case "$python" in
    /*|"") ;;
    *) python="$(pwd -P)/$python" ;;
esac
if [ -z "$python" ] || ! (cd -P -- "$root" && "$python" -c 'import numpy') 2>/dev/null; then
    echo "This demo needs Python 3.10 or later and NumPy. See README.md for setup."
    if [ -t 0 ]; then printf 'Press Return to close.'; read -r answer; fi
    exit 1
fi
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 exec "$python" "$root/joint_demo.py" "$@"

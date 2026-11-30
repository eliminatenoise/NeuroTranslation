#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec "${NEUROTRANSLATE_PYTHON:-python3}" "$here/predict.py" "$@"

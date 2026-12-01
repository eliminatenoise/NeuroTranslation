#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
python=${NEUROTRANSLATE_PYTHON:-python3}
if [ -z "${NEUROTRANSLATE_PYTHON:-}" ] && [ -x .venv/bin/python ]; then
    python=.venv/bin/python
fi
exec "$python" forecast.py "$@"

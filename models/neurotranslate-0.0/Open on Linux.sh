#!/bin/sh
set -eu
root=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd -P) || exit 1
exec xdg-open "$root/results.html"

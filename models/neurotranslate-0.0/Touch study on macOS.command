#!/bin/sh
set -eu
root=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
exec /bin/sh "$root/Demo on macOS.command" --touch "$@"

#!/bin/sh
set -eu
CDPATH='' cd -P -- "$(dirname -- "$0")"
exec open "$(pwd -P)/results.html"

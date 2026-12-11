#!/bin/sh
set -eu
directory=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -n "${BROWSER:-}" ] && command -v "$BROWSER" >/dev/null 2>&1; then
  exec "$BROWSER" "$directory/index.html"
fi
exec xdg-open "$directory/index.html"

#!/bin/sh
# Thin wrapper for publish-public.py (dual-publish export engine).
# Default is dry-run; --push is passed through only in approved runs.
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$DIR/publish-public.py" "$@"

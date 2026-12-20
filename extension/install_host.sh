#!/usr/bin/env bash
# For people working from a clone: find doxxx-bridge on PATH or in the repo venv
# and run its installer. With doxxx installed, run the command directly:
#
#   doxxx-bridge install <extension-id> [browser]
set -euo pipefail

VENV_BRIDGE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/.venv/bin/doxxx-bridge"

if command -v doxxx-bridge >/dev/null; then
  exec doxxx-bridge install "$@"
elif [[ -x "$VENV_BRIDGE" ]]; then
  exec "$VENV_BRIDGE" install "$@"
fi
echo "error: doxxx-bridge not found. Install doxxx first: pip install -e . (from the repo root)" >&2
exit 1

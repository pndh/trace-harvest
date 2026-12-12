#!/bin/bash
# Removes what install added (see uninstall.py), then uv if install put it there.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
uv run -q --python 3.12 python uninstall.py
if [ -f .installed-uv ]; then
  uv cache clean -q || true
  rm -rf "$(uv python dir)"
  rm -f "$HOME/.local/bin/uv" "$HOME/.local/bin/uvx"
  rm -f .installed-uv
  echo "removed uv (install added it)"
fi

#!/bin/bash
# Sets up a local Docent (backend + worker, no web UI) that judges with an OpenAI-compatible endpoint.
set -euo pipefail
cd "$(dirname "$0")"
command -v docker >/dev/null || { echo "Install Docker Desktop (or OrbStack) first."; exit 1; }
docker info >/dev/null 2>&1 || { echo "Start Docker first."; exit 1; }
command -v git >/dev/null || { echo "Install git first."; exit 1; }
# Remember if uv was ours, so uninstall removes it only then.
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh && touch .installed-uv; }
export PATH="$HOME/.local/bin:$PATH"
uv run -q --python 3.12 python setup_docent.py

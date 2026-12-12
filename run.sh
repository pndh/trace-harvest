#!/bin/bash
# Upload local agent sessions to the local Docent, then rank them. Extra args go to harvest.py (e.g. --limit 50).
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
export DOCENT_SERVER_URL=http://localhost:8888 DOCENT_WEB_URL=http://localhost:3000
DOCENT_API_KEY=$(cat .docent-key)
export DOCENT_API_KEY
uv run -q --python 3.12 --with ./docent/docent --with requests python harvest.py "$@"
uv run -q --python 3.12 --with requests python rank.py

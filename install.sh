#!/bin/bash
# Sets up a local Docent (backend + worker, no web UI) that judges with an OpenAI-compatible endpoint.
set -euo pipefail
cd "$(dirname "$0")"

DOCENT_COMMIT=731cbd32a553c3b0ffbbda843f7df1b2bb95dbb8
BASE_URL=${OPENAI_BASE_URL:-https://api.router.agentfan.club/inference/v1}

command -v docker >/dev/null || { echo "Install Docker Desktop (or OrbStack) first."; exit 1; }
docker info >/dev/null 2>&1 || { echo "Start Docker Desktop first."; exit 1; }
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

if [ ! -d docent ]; then
  git clone -q https://github.com/TransluceAI/docent docent
  git -C docent checkout -q "$DOCENT_COMMIT"
  git -C docent apply ../docent.patch
fi

if [ ! -f docent/.env ]; then
  key=${OPENAI_API_KEY:-}
  [ -n "$key" ] || { read -rsp "Model API key: " key; echo; }
  KEY="$key" BASE_URL="$BASE_URL" python3 - <<'EOF'
import os, re
s = open("docent/.env.template").read()
s = re.sub(r"(?m)^(ANTHROPIC|GOOGLE)_API_KEY=.*$", r"\1_API_KEY=", s)
s = re.sub(r"(?m)^OPENAI_API_KEY=.*$", lambda m: f"OPENAI_API_KEY={os.environ['KEY']}\nOPENAI_BASE_URL={os.environ['BASE_URL']}", s)
open("docent/.env", "w").write(s)
EOF
  chmod 644 docent/.env  # the backend image reads it as a non-root user
fi

(cd docent && docker compose up -d --build backend worker)
echo -n "Waiting for Docent"
until curl -sf localhost:8888/rest/ping >/dev/null; do echo -n .; sleep 3; done; echo
docker exec docent_backend sh -c "cd /app && alembic upgrade head" >/dev/null

if [ ! -s .docent-key ]; then
  jar=$(mktemp)
  curl -sf -c "$jar" -X POST localhost:8888/rest/signup -H 'Content-Type: application/json' \
    -d '{"email":"local@harvest.local","password":"harvest-local"}' >/dev/null
  curl -sf -b "$jar" -X POST localhost:8888/rest/api-keys -H 'Content-Type: application/json' \
    -d '{"name":"harvest"}' | python3 -c "import json,sys; print(json.load(sys.stdin)['api_key'], end='')" > .docent-key
  chmod 600 .docent-key
  rm -f "$jar"
fi
echo "Ready. Next: ./run.sh"

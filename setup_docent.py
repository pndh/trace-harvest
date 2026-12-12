"""Clone and patch Docent, write its .env, start the backend and worker, and create a local API key.

Called by install.sh and install.ps1. Safe to run again: each step is skipped if already done.
"""

from __future__ import annotations

import getpass
import http.cookiejar
import json
import urllib.error
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

DOCENT_COMMIT = "731cbd32a553c3b0ffbbda843f7df1b2bb95dbb8"
BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.router.agentfan.club/inference/v1")
SERVER = "http://localhost:8888/rest"
HERE = Path(__file__).resolve().parent
DOCENT = HERE / "docent"


def run(*cmd: str, cwd: Path = HERE) -> None:
    subprocess.run(cmd, cwd=cwd, check=True)


def clone() -> None:
    if DOCENT.exists():
        return
    # autocrlf off: on Windows, CRLF checkouts would break the patch and the Linux images.
    run("git", "-c", "core.autocrlf=false", "clone", "-q", "https://github.com/TransluceAI/docent", str(DOCENT))
    run("git", "-c", "core.autocrlf=false", "checkout", "-q", DOCENT_COMMIT, cwd=DOCENT)
    run("git", "apply", str(HERE / "docent.patch"), cwd=DOCENT)


def write_env() -> None:
    env = DOCENT / ".env"
    if env.exists():
        return
    key = os.environ.get("OPENAI_API_KEY") or getpass.getpass("Model API key: ")
    s = (DOCENT / ".env.template").read_text()
    s = re.sub(r"(?m)^(ANTHROPIC|GOOGLE)_API_KEY=.*$", r"\1_API_KEY=", s)
    s = re.sub(r"(?m)^OPENAI_API_KEY=.*$", lambda m: f"OPENAI_API_KEY={key}\nOPENAI_BASE_URL={BASE_URL}", s)
    env.write_bytes(s.encode())  # LF line endings on every OS
    if os.name != "nt":
        env.chmod(0o644)  # the backend image reads it as a non-root user


def wait_for_server() -> None:
    print("Waiting for Docent", end="", flush=True)
    for _ in range(200):
        try:
            urllib.request.urlopen(f"{SERVER}/ping", timeout=3)
            print()
            return
        except OSError:
            print(".", end="", flush=True)
            time.sleep(3)
    raise SystemExit("\nDocent did not start; see: docker logs docent_backend")


def create_key() -> None:
    keyfile = HERE / ".docent-key"
    if keyfile.exists() and keyfile.read_text().strip():
        return
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def post(path: str, body: dict) -> dict:
        req = urllib.request.Request(f"{SERVER}/{path}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        return json.load(opener.open(req))

    creds = {"email": "local@harvest.local", "password": "harvest-local"}
    try:
        post("signup", creds)
    except urllib.error.HTTPError as e:
        if e.code != 409:  # 409: the account exists from an earlier run
            raise
        post("login", creds)
    keyfile.write_text(post("api-keys", {"name": "harvest"})["api_key"])


# Pulled, not built, so other projects may use them too. uninstall.py removes them only if they were
# not on this machine before the first install.
SHARED_IMAGES = ["pgvector/pgvector:pg15", "redis:alpine"]


def record_preexisting_images() -> None:
    marker = HERE / ".preexisting-images"
    if marker.exists():
        return
    present = [img for img in SHARED_IMAGES
               if subprocess.run(["docker", "image", "inspect", img], capture_output=True).returncode == 0]
    marker.write_text("\n".join(present))


def main() -> None:
    clone()
    write_env()
    record_preexisting_images()
    run("docker", "compose", "-p", "trace-harvest", "up", "-d", "--build", "backend", "worker", cwd=DOCENT)
    wait_for_server()
    run("docker", "exec", "docent_backend", "sh", "-c", "cd /app && alembic upgrade head")
    create_key()
    print("Ready. Next: ./run.sh (macOS, Linux) or .\\run.ps1 (Windows)")


if __name__ == "__main__":
    main()

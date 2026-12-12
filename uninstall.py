"""Remove what install added, and nothing else.

Removed: this project's Docent containers, its database volume (the uploaded sessions), the images
it built, the Docent source, and the Postgres and Redis images if install pulled them and no other
container uses them. Kept: everything else in Docker (other images, containers, volumes and the
shared build cache) and ranking.csv.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCENT = HERE / "docent"
SHARED_IMAGES = ["pgvector/pgvector:pg15", "redis:alpine"]


def docker(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], capture_output=True, text=True)


def main() -> None:
    if DOCENT.exists():
        # Scoped to this compose project: its containers, its named volume, and the images it built.
        subprocess.run(["docker", "compose", "-p", "trace-harvest", "down", "--volumes", "--rmi", "local"], cwd=DOCENT, check=False)

    marker = HERE / ".preexisting-images"
    preexisting = set(marker.read_text().split()) if marker.exists() else set(SHARED_IMAGES)
    for img in SHARED_IMAGES:
        if img in preexisting:
            print(f"kept {img} (it was here before install)")
            continue
        if docker("ps", "-a", "-q", "--filter", f"ancestor={img}").stdout.strip():
            print(f"kept {img} (another container uses it)")
            continue
        if docker("rmi", img).returncode == 0:
            print(f"removed {img}")

    shutil.rmtree(DOCENT, ignore_errors=True)
    for name in (".docent-key", ".collection", ".preexisting-images"):
        (HERE / name).unlink(missing_ok=True)
    print("Done. ranking.csv and harvest-export.zip are kept; delete this folder when you no longer need it.")


if __name__ == "__main__":
    main()

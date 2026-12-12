# trace-harvest

Ranks your Claude Code and Codex sessions by how good a seed each would be for an RL environment, using a
local [Docent](https://github.com/TransluceAI/docent) (Apache 2.0) with an OpenAI-compatible judge model.

**Privacy:** Docent runs locally, but the judge model does not. Session text (prompts, replies, code, commands
and their output) is sent to `OPENAI_BASE_URL`, by default `api.router.agentfan.club`. Before upload,
`harvest.py` masks common API keys and tokens, `KEY=`/`TOKEN=`/`PASSWORD=` values, private keys, emails, IP
addresses, your home path and your username. It cannot catch everything, such as names or secrets written in
plain prose, so don't run it on sessions you can't share.

macOS and Linux:

```
./install.sh            # once: builds Docent's backend and worker in Docker, asks for the model API key
./run.sh --limit 30     # uploads the 30 most recent sessions, writes ranking.csv and harvest-export.zip
```

`harvest-export.zip` holds `ranking.csv` and the masked transcripts of runs scoring 6 or more, to send to
whoever collects them. Look through it before sending.

On macOS, clone it outside `~/Documents`, `~/Desktop` and `~/Downloads`, which macOS restricts. Copy
`ranking.csv` and `harvest-export.zip` elsewhere before you delete the folder.

Windows (PowerShell):

```
powershell -ExecutionPolicy Bypass -File install.ps1
powershell -ExecutionPolicy Bypass -File run.ps1 --limit 30
```

## Uninstall

`./uninstall.sh` (or `uninstall.ps1`) removes only what install added: this project's Docent containers,
its database (the uploaded sessions), the images it built, the Docent source, the Postgres and Redis images
if install pulled them and nothing else uses them, and uv if install added it. Other Docker images,
containers, volumes, `ranking.csv` and `harvest-export.zip` are kept. Docker's shared build cache is kept too; `docker builder
prune` frees it but also clears other projects' cache.

## Compatibility

| OS | Status |
|---|---|
| Linux x86_64 | tested (Fedora 44, Docker 29) |
| macOS | tested with Colima (no admin password needed); Docker Desktop or OrbStack should also work |
| Windows 10/11 | untested; needs Docker Desktop (WSL 2 backend) and Git for Windows |

All need Docker, git and internet access; `uv` (which provides Python 3.12) is installed if missing.

## Disk space

| Item | Size |
|---|---|
| Docker images (backend and worker share layers, Postgres with pgvector, Redis) | about 1.8 GB |
| Docker build cache, while building (`docker builder prune` frees it) | about 1-2 GB |
| Database | about 1 MB per session |
| This repo and the Docent source | under 10 MB |

Docker Desktop itself is not counted. Docent's web UI is not built (its public frontend does not build), so
results come out as `ranking.csv`.

## Changes to Docent

`docent.patch`, applied to Docent commit `731cbd3`:

- Every Docent function uses `deepseek-v4.1-flash` through the OpenAI client, so `OPENAI_BASE_URL` can point
  at any OpenAI-compatible endpoint.
- Backend image: `tokenizers` 0.20.3 instead of the locked 0.13.3, which has no Python 3.12 wheel.
- Longer timeouts (judge call 600 s, worker job 6 h) for a slower judge model.
- At most 8 judge calls at once (Docent's default is 100), and up to 8 tries with backoff, so a shared
  endpoint is not flooded with requests that fail.

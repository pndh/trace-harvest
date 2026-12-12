# trace-harvest

Ranks your Claude Code and Codex sessions by how good a seed each would be for an RL environment, using a
local [Docent](https://github.com/TransluceAI/docent) (Apache 2.0) with an OpenAI-compatible judge model.

```
./install.sh            # once: builds Docent's backend and worker in Docker, asks for the model API key
./run.sh --limit 30     # uploads the 30 most recent sessions and writes ranking.csv
```

## Compatibility

| OS | Status |
|---|---|
| Linux x86_64 | tested (Fedora 44, Docker 29) |
| macOS (Apple Silicon or Intel) | expected to work, untested; needs Docker Desktop or OrbStack, and git |
| Windows | not supported (bash scripts); WSL2 untested |

Needs about 6 GB of disk for the Docker images. Docent's web UI is not built (its public frontend does not
build), so results come out as `ranking.csv`.

## Changes to Docent

`docent.patch`, applied to Docent commit `731cbd3`:

- Every Docent function uses `deepseek-v4.1-flash` through the OpenAI client, so `OPENAI_BASE_URL` can point
  at any OpenAI-compatible endpoint.
- Backend image: `tokenizers` 0.20.3 instead of the locked 0.13.3, which has no Python 3.12 wheel.
- Longer timeouts (judge call 600 s, worker job 6 h) for a slower judge model.

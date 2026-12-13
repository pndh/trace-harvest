# trace-harvest

Ranks your Claude Code and Codex sessions by how good an RL task each would make, using a local
[Docent](https://github.com/TransluceAI/docent) and an OpenAI-compatible judge model.

**Privacy:** session text (prompts, code, command output) goes to the judge at `OPENAI_BASE_URL`, by
default `api.router.agentfan.club`. Keys, tokens, emails, IPs and your username are masked first, but not
everything can be caught. Don't run it on sessions you can't share.

## Run

Needs Docker and git. On macOS, Colima works without admin; clone outside `~/Documents`, `~/Desktop` and
`~/Downloads`.

```
./install.sh            # once; asks for the judge API key
./run.sh --limit 30     # 30 most recent sessions
```

Windows: `install.ps1` and `run.ps1` (`powershell -ExecutionPolicy Bypass -File ...`).

You get `ranking.csv` and `harvest-export.zip` (the ranking plus transcripts scoring 6+). Check the zip
before sending it.

## Example output

From my own sessions (explanations cut short):

| score | label | name | explanation |
|---|---|---|---|
| 9 | strong | claude-code:a1121c62 part 7/27 | The agent's verifier was exploitable: a one-line `os._exit(0)` appended to `walstore/__init__.py` earned full reward despite doing nothing... |
| 8 | strong | claude-code:a1121c62 part 22/27 | A reviewer found two reward-1 cheats: replaying the fixed 16-run order via the unwiped verifier home, and hashing the starter store... |
| 1 | no | claude-code:3f24543b part 22/27 | The session is a form-filling automation run... |

The top session became
[wal-verifier-hardening](https://app.primeintellect.ai/dashboard/environments/pndh/wal-verifier-hardening),
an environment on the Prime Intellect Environments Hub with results for 13 models.

## Uninstall

`./uninstall.sh` (or `uninstall.ps1`) removes only what install added. Other Docker stuff, `ranking.csv`
and the zip are kept. Docker's build cache (1-2 GB) is kept too; `docker builder prune` clears it.

Takes about 2 GB of Docker images while installed. Tested on Linux and macOS, not Windows.

## Changes to Docent

`docent.patch` on commit `731cbd3`: every judge call uses `deepseek-v4.1-flash` via the OpenAI client,
`tokenizers` bumped to 0.20.3, longer timeouts, and at most 8 judge calls at once.

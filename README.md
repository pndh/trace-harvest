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

## Uninstall

`./uninstall.sh` (or `uninstall.ps1`) removes only what install added. Other Docker stuff, `ranking.csv`
and the zip are kept. Docker's build cache (1-2 GB) is kept too; `docker builder prune` clears it.

Takes about 2 GB of Docker images while installed. Tested on Linux and macOS, not Windows.

## Changes to Docent

`docent.patch` on commit `731cbd3`: every judge call uses `deepseek-v4.1-flash` via the OpenAI client,
`tokenizers` bumped to 0.20.3, longer timeouts, and at most 8 judge calls at once.

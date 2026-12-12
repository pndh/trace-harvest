"""Score every agent run in the harvest collection with a Docent rubric and write a ranking.

The rubric asks whether a moment in the run could become an RL environment: the agent
failed or was corrected, the task can be graded by a program, and it is too hard for the
average undergraduate (the Terminal-Bench bar).
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import requests

EXPORT_MIN_SCORE = 6   # runs scoring at least this go into harvest-export.zip

RUBRIC = """\
Decide whether this coding-agent session contains a good seed for a reinforcement-learning task.

A good seed has all of these:
1. Failure: at some point the agent's work was wrong, incomplete or exploitable, and this was
   discovered (by a test, a reviewer, the user, or the agent itself). Cite where.
2. Gradable: a program could check a fix automatically (tests, a verifier, an exact output),
   without a human judging style.
3. Hard: an average computer-science undergraduate could not solve it in a few hours. It needs
   expert knowledge (systems, security, concurrency, numerics, ML infrastructure, and so on).
4. Self-contained: the code and data needed to rebuild the starting point are in the session or
   a repository it names; no private services or credentials are essential.

score: 0-10. 0-3 misses a criterion clearly; 4-6 plausible but weak on one; 7-10 meets all four.
label: "strong" for 7-10, "maybe" for 4-6, "no" for 0-3.
explanation: two or three sentences, naming the failure and why it is or is not hard, with citations.
"""

SCHEMA = {
    "type": "object",
    "properties": {
        "explanation": {"type": "string", "citations": True},
        "label": {"type": "string", "enum": ["strong", "maybe", "no"]},
        "score": {"type": "integer", "minimum": 0, "maximum": 10},
    },
}


def main() -> None:
    server = os.environ["DOCENT_SERVER_URL"].rstrip("/") + "/rest"
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {os.environ['DOCENT_API_KEY']}"
    cid = Path(".collection").read_text().strip()

    rubric = s.post(f"{server}/rubric/{cid}/rubric",
                    json={"rubric": {"rubric_text": RUBRIC, "output_schema": SCHEMA}})
    rubric.raise_for_status()
    rid = rubric.json()
    rid = rid if isinstance(rid, str) else rid.get("id")
    s.post(f"{server}/rubric/{cid}/{rid}/evaluate", json={}).raise_for_status()

    total = len(s.get(f"{server}/{cid}/agent_run_ids").json())
    while True:
        state = s.get(f"{server}/rubric/{cid}/{rid}/rubric_run_state").json()
        done = len(state["results"])
        print(f"rank: {done}/{total} scored", flush=True)
        if state["job_id"] is None or done >= total:
            break
        time.sleep(15)

    runs = {}
    rows = []
    for r in state["results"]:
        aid = r["agent_run_id"]
        if aid not in runs:
            runs[aid] = s.get(f"{server}/{cid}/agent_run", params={"agent_run_id": aid}).json() or {}
        meta = runs[aid].get("metadata", {})
        out = r.get("output", {})
        expl = out.get("explanation")
        expl = expl.get("text", "") if isinstance(expl, dict) else expl or ""
        rows.append({"score": out.get("score", 0), "label": out.get("label", ""),
                     "name": runs[aid].get("name", ""), "project": meta.get("project", ""),
                     "file": meta.get("file", ""), "explanation": " ".join(str(expl).split())})
    rows.sort(key=lambda x: -(x["score"] or 0))
    with open("ranking.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["score"])
        w.writeheader()
        w.writerows(rows)
    print(f"rank: wrote ranking.csv ({len(rows)} runs)")

    # Bundle the ranking and the (already masked) transcripts of the best runs, to send to someone.
    best = [r for r in state["results"] if (r.get("output", {}).get("score") or 0) >= EXPORT_MIN_SCORE]
    with zipfile.ZipFile("harvest-export.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write("ranking.csv")
        for r in best:
            run = runs[r["agent_run_id"]]
            name = f"{int(r['output']['score']):02d}-{run.get('name', r['agent_run_id'])}".replace("/", "of").replace(" ", "_")
            z.writestr(f"runs/{name.replace(':', '-')}.json", json.dumps({"judge": r["output"], "run": run}, indent=1))
    print(f"rank: wrote harvest-export.zip ({len(best)} runs scoring {EXPORT_MIN_SCORE}+, plus ranking.csv)")
    for row in rows[:10]:
        print(f"{row['score']:>3}  {row['label']:<6}  {row['name']}  {row['project']}")
    if not rows:
        sys.exit("rank: no results; check the worker logs (docker logs docent_worker)")


if __name__ == "__main__":
    main()

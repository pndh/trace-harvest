"""Upload local Claude Code and Codex sessions to a self-hosted Docent collection.

Each session becomes one agent run (long sessions are split into parts). Tool calls and
their outputs are kept as text, truncated, so a judge model can read the whole run.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from docent import Docent
from docent.data_models import AgentRun, Transcript
from docent.data_models.chat import parse_chat_message

MAX_MSG = 4_000        # characters kept per message
MAX_RUN = 60_000       # characters per agent run (~15k tokens); longer sessions are split
MIN_TURNS = 4          # skip sessions shorter than this


def clip(text: str, n: int = MAX_MSG) -> str:
    text = text.strip()
    return text if len(text) <= n else text[: n // 2] + "\n[... truncated ...]\n" + text[-n // 2:]


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for c in content:
            if isinstance(c, dict):
                parts.append(c.get("text") or c.get("content") or "")
                if isinstance(parts[-1], list):
                    parts[-1] = text_of(parts[-1])
        return "\n".join(p for p in parts if p)
    return ""


def claude_messages(path: Path) -> list[dict]:
    msgs = []
    for line in path.open(errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") not in ("user", "assistant") or d.get("isSidechain"):
            continue
        m = d.get("message") or {}
        content = m.get("content")
        if isinstance(content, str):
            msgs.append({"role": d["type"], "content": clip(content)})
            continue
        for c in content or []:
            t = c.get("type")
            if t == "text" and c.get("text", "").strip():
                msgs.append({"role": d["type"], "content": clip(c["text"])})
            elif t == "tool_use":
                msgs.append({"role": "assistant",
                             "content": clip(f"[tool call: {c.get('name')}]\n{json.dumps(c.get('input'))}")})
            elif t == "tool_result":
                msgs.append({"role": "tool", "content": clip(text_of(c.get("content")) or "(empty)")})
    return msgs


def codex_messages(path: Path) -> list[dict]:
    msgs = []
    for line in path.open(errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "response_item":
            continue
        p = d.get("payload") or {}
        t = p.get("type")
        if t == "message" and p.get("role") in ("user", "assistant"):
            text = text_of(p.get("content"))
            if text.strip() and not text.lstrip().startswith(("<environment_context", "<user_instructions", "# AGENTS.md")):
                msgs.append({"role": p["role"], "content": clip(text)})
        elif t in ("function_call", "custom_tool_call"):
            msgs.append({"role": "assistant",
                         "content": clip(f"[tool call: {p.get('name')}]\n{p.get('arguments') or p.get('input') or ''}")})
        elif t in ("function_call_output", "custom_tool_call_output"):
            out = p.get("output")
            msgs.append({"role": "tool", "content": clip(out if isinstance(out, str) else json.dumps(out))})
    return msgs


def split(msgs: list[dict]) -> list[list[dict]]:
    parts, cur, size = [], [], 0
    for m in msgs:
        if cur and size + len(m["content"]) > MAX_RUN:
            parts.append(cur)
            cur, size = [], 0
        cur.append(m)
        size += len(m["content"])
    return parts + [cur] if cur else parts


def sessions() -> list[tuple[str, Path]]:
    home = Path.home()
    found = [("claude-code", p) for p in (home / ".claude" / "projects").glob("*/*.jsonl")]
    found += [("codex", p) for p in (home / ".codex" / "sessions").glob("*/*/*/*.jsonl")]
    return sorted(found, key=lambda x: x[1].stat().st_mtime, reverse=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection", default="harvest")
    ap.add_argument("--limit", type=int, default=0, help="only the N most recent sessions")
    args = ap.parse_args()

    runs = []
    for agent, path in sessions()[: args.limit or None]:
        msgs = claude_messages(path) if agent == "claude-code" else codex_messages(path)
        if sum(m["role"] == "user" for m in msgs) < 1 or len(msgs) < MIN_TURNS:
            continue
        project = path.parent.name if agent == "claude-code" else ""
        parts = split(msgs)
        for i, part in enumerate(parts):
            runs.append(AgentRun(
                name=f"{agent}:{path.stem[:8]}" + (f" part {i + 1}/{len(parts)}" if len(parts) > 1 else ""),
                transcripts=[Transcript(messages=[parse_chat_message(m) for m in part])],
                metadata={"agent": agent, "project": project, "session": path.stem,
                          "part": i + 1, "parts": len(parts), "file": str(path)},
            ))
    print(f"harvest: {len(runs)} agent runs")

    client = Docent(server_url=os.environ["DOCENT_SERVER_URL"], web_url=os.environ["DOCENT_WEB_URL"],
                    api_key=os.environ["DOCENT_API_KEY"])
    cid = client.create_collection(name=args.collection, description="Local agent sessions")
    client.add_agent_runs(cid, runs, batch_size=20)
    Path(".collection").write_text(cid)
    print(f"harvest: collection {cid}")


if __name__ == "__main__":
    main()

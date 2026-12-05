#!/usr/bin/env python3
"""Where did my money go? Reads your Claude Code history and shows you.

Run it:
    python3 where_did_my_money_go.py            # last 30 days
    python3 where_did_my_money_go.py --days 7

It reads the session logs Claude Code already keeps on your machine
(~/.claude/projects/*/*.jsonl, plus subagent runs in
*/<session>/subagents/*.jsonl). Nothing is sent anywhere. No API key needed.

It answers five questions:
  1. What would my usage cost at API prices, and which model ate it?
  2. How much of it was the agent re-reading its own old conversation?
  3. Which sessions cost the most? (Your runaway job is usually on this list.)
  4. How many sessions grew too big? (Over 150k tokens of context.)
  5. How often did I pay to restart a cold session, and how often did my
     agent sit and wait (sleep, watch, "is it done yet")?
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

# Dollars per million tokens: (input, output). Edit if prices change.
PRICES = {
    "fable": (8.00, 40.00),
    "opus": (4.00, 20.00),
    "sonnet": (2.00, 10.00),
    "haiku": (0.10, 0.50),
}
# Dollars per million tokens to re-read saved (cached) context. Each model
# has its own rate: Opus 5.5 and Sonnet 5.5 charge 5% of input, Fable 2.5%.
READ_AGAIN = {
    "fable": 0.20,
    "opus": 0.20,
    "sonnet": 0.10,
    "haiku": 0.01,
}
WRITE_5M = 1.25     # saving context for 5 minutes costs 125%
WRITE_1H = 2.00     # saving context for 1 hour costs 200%
TOO_BIG = 150_000   # a session this big should have written a handoff note
COLD_GAP_MIN = 60   # a gap this long means the saved context has expired
COLD_MIN_TOKENS = 30_000

WAITING = re.compile(
    r"\bsleep\s+(\d+)|\bwatch\s|until\b.*;\s*do|while\s+true|gh\s+(pr|run)\s+(checks|watch)|--watch\b"
)


def is_waiting(command: str) -> bool:
    """Same rule as hooks/no_waiting.py: a pause of 5 seconds or less is fine."""
    for m in WAITING.finditer(command):
        if m.group(1) is not None and int(m.group(1)) <= 5:
            continue
        return True
    return False


def family(model: str) -> str | None:
    model = (model or "").lower()
    for name in PRICES:
        if name in model:
            return name
    return None


def turn_cost(fam: str, u: dict) -> tuple[float, float]:
    """Return (total dollars, dollars spent re-reading old context)."""
    pin, pout = PRICES[fam]
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
    w5m = cc.get("ephemeral_5m_input_tokens", 0) or 0
    if not cc:
        w5m = u.get("cache_creation_input_tokens", 0) or 0
    reread = (u.get("cache_read_input_tokens", 0) or 0) * READ_AGAIN[fam] / 1e6
    total = (
        (u.get("input_tokens", 0) or 0) * pin
        + w5m * pin * WRITE_5M
        + w1h * pin * WRITE_1H
        + (u.get("output_tokens", 0) or 0) * pout
    ) / 1e6 + reread
    return total, reread


def parse_ts(s: str) -> float:
    try:
        return time.mktime(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return 0.0


def scan(root: Path, since: float) -> dict:
    by_model = defaultdict(float)
    sessions = {}
    totals = {"cost": 0.0, "reread": 0.0, "cold": 0, "cold_cost": 0.0, "waits": 0}
    # Subagent runs live one folder down, in <session>/subagents/. Skip them and
    # you miss every helper agent's bill.
    paths = list(root.glob("*/*.jsonl")) + list(root.glob("*/*/subagents/*.jsonl"))
    for path in paths:
        try:
            if path.stat().st_mtime < since:
                continue
            fh = path.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        seen, last_t = set(), 0.0
        s = {"cost": 0.0, "peak": 0, "turns": 0, "project": (path.parents[2] if path.parent.name == "subagents" else path.parent).name, "title": ""}
        with fh:
            for line in fh:
                if '"usage"' not in line and '"tool_use"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                msg = d.get("message") or {}
                if not isinstance(msg, dict):
                    continue
                t = parse_ts(d.get("timestamp", ""))
                if t and t < since:
                    continue
                for part in msg.get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Bash":
                        if is_waiting(str((part.get("input") or {}).get("command", ""))):
                            totals["waits"] += 1
                u, fam = msg.get("usage"), family(msg.get("model", ""))
                key = msg.get("id") or d.get("requestId")
                if not u or not fam or key in seen:
                    continue
                seen.add(key)
                cost, reread = turn_cost(fam, u)
                ctx = sum(u.get(k, 0) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                written = u.get("cache_creation_input_tokens", 0) or 0
                if last_t and t - last_t > COLD_GAP_MIN * 60 and written >= COLD_MIN_TOKENS:
                    totals["cold"] += 1
                    totals["cold_cost"] += written * PRICES[fam][0] * WRITE_1H / 1e6
                last_t = t or last_t
                by_model[fam] += cost
                totals["cost"] += cost
                totals["reread"] += reread
                s["cost"] += cost
                s["turns"] += 1
                s["peak"] = max(s["peak"], ctx)
        if s["turns"]:
            sessions[str(path)] = s
    return {"by_model": dict(by_model), "sessions": sessions, **totals}


def money(x: float) -> str:
    return f"${x:,.0f}" if x >= 100 else f"${x:,.2f}"


def report(r: dict, days: int) -> str:
    out = []
    total = r["cost"] or 1e-9
    n = len(r["sessions"])
    out.append(f"WHERE DID MY MONEY GO? (last {days} days, {n} sessions, at API prices)")
    out.append("")
    out.append(f"Total: {money(r['cost'])}")
    for fam, c in sorted(r["by_model"].items(), key=lambda kv: -kv[1]):
        out.append(f"  {fam:<7} {money(c):>10}  {c / total:5.0%}")
    out.append("")
    out.append(f"Re-reading old conversation: {money(r['reread'])} ({r['reread'] / total:.0%} of the total)")
    out.append("  Every turn, the agent re-reads the whole chat. Long chats make every turn cost more.")
    out.append("")
    top = sorted(r["sessions"].items(), key=lambda kv: -kv[1]["cost"])[:5]
    out.append("Your 5 most expensive sessions:")
    for path, s in top:
        share = s["cost"] / total
        flag = "   <- look at this one" if share > 0.2 else ""
        out.append(f"  {money(s['cost']):>10}  {share:4.0%}  {s['turns']:>5} turns  peak {s['peak'] // 1000}k  {s['project'][-40:]}{flag}")
    out.append("")
    big = sum(1 for s in r["sessions"].values() if s["peak"] > TOO_BIG)
    out.append(f"Sessions that grew past {TOO_BIG // 1000}k tokens: {big} of {n}")
    out.append("  Fix: write a handoff note and start fresh (try the /handoff command in this repo).")
    out.append("")
    out.append(f"Cold restarts (came back after {COLD_GAP_MIN}+ minutes): {r['cold']}, about {money(r['cold_cost'])}")
    out.append("  Fix: finish the session instead of leaving it open to come back to.")
    out.append("")
    out.append(f"Times an agent sat and waited (sleep, watch, polling): {r['waits']}")
    out.append("  Fix: let a script wait (wait_until_changed.py) and block it with hooks/no_waiting.py.")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    a = ap.parse_args(argv)
    root = Path(a.root)
    if not root.is_dir():
        print(f"No Claude Code history found at {root}", file=sys.stderr)
        return 1
    print(report(scan(root, time.time() - a.days * 86400), a.days))
    return 0


if __name__ == "__main__":
    sys.exit(main())

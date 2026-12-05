"""Spend guard: a budget cap that cannot forget.

We learned these rules the hard way. One background job used 75% of all our
AI time for three weeks while two "guards" watched.

1. The count lives on disk, behind a file lock. Restarts and forked processes
   all share one count. A cap kept in memory resets every time a process starts.
2. It is on by default. A job nobody listed gets the default cap, not a free pass.
3. It caps minutes as well as calls. Minutes are what burn your usage.
4. If the guard itself breaks, it lets the call through. A broken guard should
   not take down every agent you run.

Usage:
    guard = SpendGuard("state/spend.json")
    with guard.run("nightly-summary"):
        call_your_model()
"""
from __future__ import annotations

import fcntl
import json
import os
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone

DEFAULT_LIMITS = {"default": {"calls": 200, "minutes": 120}}
DEFAULT_TOTAL = {"calls": 1000, "minutes": 600}


class SpendCapReached(Exception):
    pass


class SpendGuard:
    def __init__(self, path, limits=None, total=None, clock=time.time):
        self.path = path
        self.limits = {**DEFAULT_LIMITS, **(limits or {})}
        self.total = total or DEFAULT_TOTAL
        self.clock = clock

    def _day(self):
        return datetime.fromtimestamp(self.clock(), timezone.utc).strftime("%Y-%m-%d")

    @contextmanager
    def _state(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                state = json.loads(f.read() or "{}")
            except json.JSONDecodeError:
                state = {}
            if state.get("day") != self._day():
                state = {"day": self._day(), "jobs": {}}
            yield state
            f.seek(0)
            f.truncate()
            f.write(json.dumps(state, indent=1))

    def _limit(self, job):
        return self.limits.get(job, self.limits["default"])

    def check(self, job):
        """Return (allowed, reason). Fails open if the state file is unusable."""
        try:
            with self._state() as s:
                used = s["jobs"].get(job, {"calls": 0, "minutes": 0.0})
                cap = self._limit(job)
                if used["calls"] >= cap["calls"]:
                    return False, f"{job}: {used['calls']} calls today, cap {cap['calls']}"
                if used["minutes"] >= cap["minutes"]:
                    return False, f"{job}: {used['minutes']:.0f} minutes today, cap {cap['minutes']}"
                calls = sum(j["calls"] for j in s["jobs"].values())
                minutes = sum(j["minutes"] for j in s["jobs"].values())
                if calls >= self.total["calls"] or minutes >= self.total["minutes"]:
                    return False, f"all jobs: daily total reached ({calls} calls, {minutes:.0f} minutes)"
                return True, "ok"
        except OSError as e:
            print(f"spend_guard: state unreadable ({e}); allowing call", file=sys.stderr)
            return True, "guard error, failed open"

    def record(self, job, minutes):
        try:
            with self._state() as s:
                used = s["jobs"].setdefault(job, {"calls": 0, "minutes": 0.0})
                used["calls"] += 1
                used["minutes"] += minutes
        except OSError as e:
            print(f"spend_guard: could not record ({e})", file=sys.stderr)

    @contextmanager
    def run(self, job):
        ok, reason = self.check(job)
        if not ok:
            raise SpendCapReached(reason)
        start = self.clock()
        try:
            yield
        finally:
            self.record(job, (self.clock() - start) / 60)

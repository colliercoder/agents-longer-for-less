#!/usr/bin/env python3
"""Three strikes: stop retrying a job whose input has not changed.

My September runaway made 3,365 AI calls on the same impossible input.
With this, the same input gets three tries, then the job stops and tells you.
A new input (the file changed, the task changed) starts a fresh count.

    from three_strikes import ThreeStrikes

    strikes = ThreeStrikes("state/strikes.json")
    if not strikes.allow("shrink-index", open("MEMORY.md").read()):
        alert("shrink-index failed 3 times on the same input. Needs a human.")
    else:
        ok = call_your_model()
        if ok:
            strikes.clear("shrink-index")
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


class ThreeStrikes:
    def __init__(self, path: str, max_tries: int = 3):
        self.path, self.max_tries = Path(path), max_tries

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}

    def allow(self, job: str, job_input: str) -> bool:
        """Count one try. False once this exact input has used up its tries."""
        state = self._load()
        fp = hashlib.sha256(job_input.encode()).hexdigest()
        entry = state.get(job) or {}
        tries = entry.get("tries", 0) if entry.get("fp") == fp else 0
        if tries >= self.max_tries:
            return False
        state[job] = {"fp": fp, "tries": tries + 1}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2))
        tmp.replace(self.path)  # saved to disk, so a restart can't reset it
        return True

    def clear(self, job: str) -> None:
        """Call after a real success."""
        state = self._load()
        if state.pop(job, None) is not None:
            self.path.write_text(json.dumps(state, indent=2))

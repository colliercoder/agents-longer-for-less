#!/usr/bin/env python3
r"""Never pay a model to wait.

A script watches something (a pull request, a CI run, a file). The model sleeps.
When the thing changes, the script wakes the model once.

We once spent 6 of our 16 daily agent sessions asking "is the test done yet?".
This replaces all of them with a script that costs nothing.

Run it from a timer (cron, systemd, launchd), once per tick:
    wait_until_changed.py --once --state state/pr42.sha \
        --check "gh pr view 42 --json state,headRefOid,statusCheckRollup" \
        --then  "claude -p 'PR 42 changed. Read it and continue the plan.'"

Or let it loop by itself:
    wait_until_changed.py --every 60 --timeout 7200 --check "..." --then "..."

Exit codes: 0 changed (and --then ran), 1 no change yet (--once), 2 timed out.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import time


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()


def run_check(cmd):
    """Return the check's output, or None if the check failed. A failed check is not a change."""
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None


def once(check, state_path, read=run_check):
    """One tick: True if the output changed since the last tick. The first tick sets the baseline."""
    out = read(check)
    if out is None:
        return False
    new = fingerprint(out)
    old = open(state_path).read().strip() if os.path.exists(state_path) else None
    with open(state_path, "w") as f:
        f.write(new)
    return old is not None and old != new


def loop(check, every, timeout, read=run_check, sleep=time.sleep, clock=time.monotonic):
    """Block until the output changes. True on change, False on timeout."""
    base = None
    start = clock()
    while clock() - start < timeout:
        out = read(check)
        if out is not None:
            fp = fingerprint(out)
            if base is None:
                base = fp
            elif fp != base:
                return True
        sleep(every)
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", required=True, help="shell command whose output you watch")
    ap.add_argument("--then", required=True, help="shell command to run once it changes (wake the agent)")
    ap.add_argument("--once", action="store_true", help="one tick, for timers; needs --state")
    ap.add_argument("--state", help="file that remembers the last fingerprint")
    ap.add_argument("--every", type=float, default=60)
    ap.add_argument("--timeout", type=float, default=7200)
    a = ap.parse_args(argv)
    if a.once:
        if not a.state:
            ap.error("--once needs --state")
        changed = once(a.check, a.state)
    else:
        changed = loop(a.check, a.every, a.timeout)
        if not changed:
            return 2
    if not changed:
        return 1
    subprocess.run(a.then, shell=True, check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())

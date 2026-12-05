#!/usr/bin/env python3
"""Claude Code hook: stop the agent from paying to wait.

When the agent tries to run a waiting loop (sleep 60, watch, "while true",
gh pr checks --watch), this hook blocks the command and tells the agent to
set a timer or a watcher script instead, then end its turn.

Install: copy this file to .claude/hooks/no_waiting.py and add the
"PreToolUse" block from settings.example.json to .claude/settings.json.
"""
import json
import re
import sys

WAITING = re.compile(
    r"\bsleep\s+(\d+)|\bwatch\s|while\s+true|until\b.*;\s*do|gh\s+(pr|run)\s+(checks|watch)|--watch\b"
)
SHORT_SLEEP = 5  # a pause of a few seconds is fine

MESSAGE = (
    "Blocked: this command waits, and waiting burns money because you stay awake the whole time. "
    "Instead, start a watcher that wakes you when something changes, for example: "
    "python3 wait_until_changed.py --check '<command>' --then '<what to do next>', "
    "or schedule a timer. Then end your turn."
)


def is_waiting(command: str) -> bool:
    for m in WAITING.finditer(command):
        if m.group(1) is not None and int(m.group(1)) <= SHORT_SLEEP:
            continue
        return True
    return False


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if event.get("tool_name") != "Bash":
        return 0
    command = str((event.get("tool_input") or {}).get("command", ""))
    if is_waiting(command):
        print(MESSAGE, file=sys.stderr)
        return 2  # exit code 2 blocks the tool call and shows the message to the agent
    return 0


if __name__ == "__main__":
    sys.exit(main())

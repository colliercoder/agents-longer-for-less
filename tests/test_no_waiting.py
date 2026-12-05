import json, subprocess, sys
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "no_waiting.py"


def run(command, tool="Bash"):
    event = {"tool_name": tool, "tool_input": {"command": command}}
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True, text=True)


def test_blocks_long_sleep():
    r = run("sleep 300 && gh pr view 42")
    assert r.returncode == 2 and "wait_until_changed" in r.stderr


def test_blocks_polling_loops():
    for cmd in ["while true; do curl -s localhost; done", "gh pr checks 42 --watch", "watch -n 5 ls",
                "until curl -sf localhost:3000; do sleep 2; done"]:
        assert run(cmd).returncode == 2, cmd


def test_allows_normal_commands_and_short_pauses():
    for cmd in ["pytest -q", "git status", "sleep 2 && curl localhost:3000", "gh pr view 42"]:
        assert run(cmd).returncode == 0, cmd


def test_ignores_other_tools_and_bad_input():
    assert run("sleep 999", tool="Read").returncode == 0
    r = subprocess.run([sys.executable, str(HOOK)], input="not json", capture_output=True, text=True)
    assert r.returncode == 0

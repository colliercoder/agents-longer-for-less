import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spend_guard import SpendCapReached, SpendGuard  # noqa: E402

DAY = 1_796_000_000.0  # a fixed moment; tests never read the wall clock


class Clock:
    def __init__(self, t=DAY):
        self.t = t

    def __call__(self):
        return self.t


def test_count_survives_a_restart(tmp_path):
    path = tmp_path / "spend.json"
    limits = {"job": {"calls": 2, "minutes": 999}}
    for _ in range(2):
        guard = SpendGuard(path, limits, clock=Clock())  # a new process every call
        with guard.run("job"):
            pass
    assert SpendGuard(path, limits, clock=Clock()).check("job")[0] is False


def test_unlisted_job_gets_the_default_cap(tmp_path):
    guard = SpendGuard(tmp_path / "s.json", {"default": {"calls": 1, "minutes": 999}}, clock=Clock())
    with guard.run("nobody-listed-me"):
        pass
    with pytest.raises(SpendCapReached):
        with guard.run("nobody-listed-me"):
            pass


def test_minutes_cap_stops_a_slow_job(tmp_path):
    clock = Clock()
    guard = SpendGuard(tmp_path / "s.json", {"slow": {"calls": 100, "minutes": 30}}, clock=clock)
    with guard.run("slow"):
        clock.t += 31 * 60
    ok, reason = guard.check("slow")
    assert not ok and "minutes" in reason


def test_total_backstop_covers_many_small_jobs(tmp_path):
    guard = SpendGuard(tmp_path / "s.json", total={"calls": 3, "minutes": 999}, clock=Clock())
    for job in ("a", "b", "c"):
        with guard.run(job):
            pass
    ok, reason = guard.check("d")
    assert not ok and "all jobs" in reason


def test_new_day_resets(tmp_path):
    clock = Clock()
    guard = SpendGuard(tmp_path / "s.json", {"default": {"calls": 1, "minutes": 999}}, clock=clock)
    with guard.run("job"):
        pass
    assert guard.check("job")[0] is False
    clock.t += 86_400
    assert guard.check("job")[0] is True


def test_corrupt_state_does_not_block_calls(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{not json")
    assert SpendGuard(path, clock=Clock()).check("job")[0] is True


def test_unwritable_state_fails_open(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("")
    guard = SpendGuard(blocker / "spend.json", clock=Clock())  # parent is a file, so open fails
    assert guard.check("job") == (True, "guard error, failed open")

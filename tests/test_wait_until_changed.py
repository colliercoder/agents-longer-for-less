import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wait_until_changed as w  # noqa: E402


def feed(*outputs):
    it = iter(outputs)
    return lambda _cmd: next(it)


def test_first_tick_only_sets_the_baseline(tmp_path):
    state = tmp_path / "s"
    assert w.once("x", str(state), read=feed("pending")) is False
    assert state.exists()


def test_tick_reports_a_change_once(tmp_path):
    state = str(tmp_path / "s")
    read = feed("pending", "pending", "passed", "passed")
    assert [w.once("x", state, read=read) for _ in range(4)] == [False, False, True, False]


def test_failed_check_is_not_a_change(tmp_path):
    state = str(tmp_path / "s")
    read = feed("pending", None, "pending")
    assert [w.once("x", state, read=read) for _ in range(3)] == [False, False, False]


def test_loop_wakes_on_change_without_a_model():
    sleeps = []
    assert w.loop("x", 60, 10_000, read=feed("a", "a", "b"), sleep=sleeps.append, clock=lambda: 0) is True
    assert sleeps == [60, 60]


def test_loop_times_out():
    t = iter(range(0, 1000, 60))
    assert w.loop("x", 60, 300, read=lambda _c: "same", sleep=lambda s: None, clock=lambda: next(t)) is False


def test_cli_runs_then_command_on_change(tmp_path):
    state, marker, src = tmp_path / "s", tmp_path / "woke", tmp_path / "src"
    src.write_text("pending")
    args = ["--once", "--state", str(state), "--check", f"cat {src}", "--then", f"touch {marker}"]
    assert w.main(args) == 1 and not marker.exists()
    src.write_text("passed")
    assert w.main(args) == 0 and marker.exists()

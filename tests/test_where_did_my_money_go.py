import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import where_did_my_money_go as w


def turn(i, ts, model="claude-opus-5-5", read=0, write=0, out=1000, cmd=None):
    content = [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}] if cmd else []
    return {"timestamp": ts, "requestId": f"r{i}", "message": {"id": f"m{i}", "model": model, "content": content,
            "usage": {"input_tokens": 0, "cache_read_input_tokens": read, "cache_creation_input_tokens": write,
                      "cache_creation": {"ephemeral_1h_input_tokens": write, "ephemeral_5m_input_tokens": 0},
                      "output_tokens": out}}}


def write_session(root, name, rows):
    p = root / "proj" / f"{name}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def test_prices_and_rereads():
    total, reread = w.turn_cost("opus", {"cache_read_input_tokens": 1_000_000, "output_tokens": 0})
    assert round(reread, 2) == 0.20 and round(total, 2) == 0.20
    total, _ = w.turn_cost("haiku", {"input_tokens": 1_000_000, "output_tokens": 1_000_000})
    assert round(total, 2) == 0.60


def test_rereads_use_each_models_own_cache_price():
    # Anthropic list prices per million cached tokens read: Opus 5.5 $0.20,
    # Sonnet 5.5 $0.10, Haiku 5.5 $0.01, Fable 5.2 $0.20. Not a flat 10%.
    expect = {"opus": 0.20, "sonnet": 0.10, "haiku": 0.01, "fable": 0.20}
    for fam, dollars in expect.items():
        total, reread = w.turn_cost(fam, {"cache_read_input_tokens": 1_000_000})
        assert round(reread, 3) == dollars, fam
        assert round(total, 3) == dollars, fam


def test_scan_finds_big_session_cold_restart_and_waiting(tmp_path):
    t = time.strftime("%Y-%m-%dT%H:", time.localtime())
    rows = [turn(1, t + "00:00", write=40_000),
            turn(1, t + "00:00", write=40_000),            # same message logged twice: count once
            turn(2, t + "01:00", read=200_000, cmd="sleep 600 && gh pr view 1")]
    later = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + 7200))
    rows.append(turn(3, later, write=50_000))              # came back two hours later
    write_session(tmp_path, "big", rows)
    write_session(tmp_path, "small", [turn(9, t + "02:00", model="claude-haiku-5-5", out=10)])
    r = w.scan(tmp_path, since=time.time() - 86400)
    assert len(r["sessions"]) == 2
    big = r["sessions"][str(tmp_path / "proj" / "big.jsonl")]
    assert big["turns"] == 3 and big["peak"] == 200_000
    assert r["cold"] == 1 and r["waits"] == 1
    text = w.report(r, 1)
    assert "past 150k tokens: 1 of 2" in text and "look at this one" in text


def test_scan_counts_subagent_runs(tmp_path):
    # Claude Code saves each subagent run in <session>/subagents/agent-*.jsonl,
    # one folder below the main session file. Those runs cost money too.
    t = time.strftime("%Y-%m-%dT%H:", time.localtime())
    write_session(tmp_path, "main", [turn(1, t + "00:00", out=100)])
    sub = tmp_path / "proj" / "main" / "subagents" / "agent-a1.jsonl"
    sub.parent.mkdir(parents=True)
    sub.write_text(json.dumps(turn(2, t + "01:00", out=100)) + "\n")
    r = w.scan(tmp_path, since=time.time() - 86400)
    assert str(sub) in r["sessions"]
    assert r["sessions"][str(sub)]["project"] == "proj"
    assert len(r["sessions"]) == 2

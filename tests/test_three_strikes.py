from three_strikes import ThreeStrikes


def test_same_input_stops_after_three(tmp_path):
    s = ThreeStrikes(str(tmp_path / "s.json"))
    assert [s.allow("job", "same") for _ in range(5)] == [True, True, True, False, False]


def test_restart_does_not_reset(tmp_path):
    p = str(tmp_path / "s.json")
    for _ in range(3):
        ThreeStrikes(p).allow("job", "same")
    assert ThreeStrikes(p).allow("job", "same") is False


def test_new_input_gets_fresh_tries(tmp_path):
    s = ThreeStrikes(str(tmp_path / "s.json"))
    for _ in range(3):
        s.allow("job", "old")
    assert s.allow("job", "new") is True


def test_clear_after_success(tmp_path):
    s = ThreeStrikes(str(tmp_path / "s.json"))
    for _ in range(3):
        s.allow("job", "same")
    s.clear("job")
    assert s.allow("job", "same") is True


def test_jobs_are_counted_separately(tmp_path):
    s = ThreeStrikes(str(tmp_path / "s.json"))
    for _ in range(3):
        s.allow("a", "same")
    assert s.allow("b", "same") is True

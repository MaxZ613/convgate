"""The comparison of newer models with Haiku 4.5: who counts, on which tasks, and when a difference counts. Hand-written solutions only."""
import json

import pytest

from convgate import score, stronger_score as s
from convgate.tables import by_task
from convgate.task import TASKS


def one(task, solution, share, rejects=False):
    """A solution that the hardened grader passes on this share of 4 seeds, at any size."""
    places = [None] * round(4 * share) + [0] * round(4 * (1 - share))
    return {"task": task, "solution": solution, "naive_rejects": rejects, "first": {} if rejects else dict.fromkeys(s.GRADERS, places)}


def test_a_solution_gets_the_same_places_as_in_the_first_study():
    folder, path = TASKS / "window_top", sorted((TASKS / "window_top" / "wrong" / "a").glob("*.py"))[0]
    seeds = (1, 2)
    for source in score.STREAMS:
        assert s.places(folder, path, source, seeds) == score.score(folder, "wrong/a", source, seeds)[path.stem]


def test_only_what_the_truth_check_calls_wrong_counts(tmp_path):
    verdicts = {"new/01": {"verdict": "wrong"}, "new/02": {"verdict": "right"}, "new/03": {"verdict": "unusable"}, "other/01": {"verdict": "wrong"}}
    (tmp_path / "t.json").write_text(json.dumps(verdicts), encoding="utf-8")
    assert s.wrong(tmp_path) == {("t", "new/01"), ("t", "other/01")}
    rows = [one("t", name, 1) for name in verdicts]
    assert [row["solution"] for row in s.rows_of("new", rows, tmp_path)] == ["new/01"]
    with pytest.raises(SystemExit, match="1 wrong"):
        s.rows_of("new", rows[1:], tmp_path)


def test_rejected_by_the_examples_passes_nowhere_without_further_scores():
    assert by_task([one("t", "x", 0, rejects=True), one("t", "y", 1)], *s.MAIN) == {"t": 0.5}


def test_only_shared_tasks_are_compared_each_counting_once():
    new = [one("both", "1", 1), one("both", "2", 0), one("new only", "1", 1)]
    old = [one("both", "1", 0), one("old only", "1", 1)]
    mine, theirs = s.shared(new, old)
    assert len(mine) == 2 and len(theirs) == 1
    report = s.table({"m": new}, old)
    assert "3 wrong solutions in 2 tasks" in report and "Tasks that both have: 1, with 2 and 1" in report
    assert "+50.0 points; higher in 1, lower in 0 of 1 tasks; too few tasks" in report


def test_a_difference_is_detected_only_if_the_interval_excludes_0():
    old = {n: 0.0 for n in range(8)}
    assert s.detected({n: 0.5 for n in range(8)}, old) is True
    assert s.detected({n: 1.0 for n in range(8)}, {n: 1.5 for n in range(8)}) is True  # either direction
    assert s.detected({n: 0.5 * (-1) ** n for n in range(8)}, old) is False
    assert s.detected({n: 0.5 for n in range(5)}, old) is None


def test_sign_flip_is_small_only_if_tasks_agree():
    assert s.sign_flip([0.1] * 10) < 0.01
    assert s.sign_flip([0.5, -0.5, 0.5, -0.5]) == 1
    assert 0.2 < s.sign_flip([1] + [0] * 9 + [0.001]) <= 1  # one task alone proves nothing


def test_per_attempt_counts_tasks_without_wrong_solutions():
    found = s.per_attempt([one("room_bookings", "1", 1), one("room_bookings", "2", 0.5)])
    assert len(found) == 24 and found["room_bookings"] == pytest.approx(0.15) and sum(found.values()) == pytest.approx(0.15)


def test_twins_need_the_same_task_and_places():
    singles = [one("t", "01__x", 0.5), one("u", "01__y", 1), one("t", "02__z", 0, rejects=True)]
    rows = [one("t", "same", 0.5), one("t", "other", 0.25), one("t", "place of u", 1), one("t", "examples", 0, rejects=True)]
    assert [row["solution"] for row in s.twins(rows, singles)] == ["same"]


def test_only_series_without_any_end_are_open():
    series = [{"every": 12, "stop": None, "times": 3}, {"every": 9, "stop": "2026-01-01", "times": None}, {"every": 2, "stop": None, "times": None}]
    assert s.longest_open_step({"series": series}) == 2 and s.longest_open_step({"series": series[:2]}) == 0


def test_nothing_is_scored_if_a_grader_changed(monkeypatch):
    def refuse():
        raise SystemExit("changed")

    monkeypatch.setattr(s.again, "require_frozen", refuse)
    monkeypatch.setattr(s, "row", lambda *_: pytest.fail("scored"))
    with pytest.raises(SystemExit, match="changed"):
        s.run(1)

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


def test_nothing_is_scored_if_a_grader_changed(monkeypatch):
    def refuse():
        raise SystemExit("changed")

    monkeypatch.setattr(s.again, "require_frozen", refuse)
    monkeypatch.setattr(s, "row", lambda *_: pytest.fail("scored"))
    with pytest.raises(SystemExit, match="changed"):
        s.run(1)

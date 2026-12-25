"""The labels of set C hold together, and the versions with a single mistake are made as they say."""
import json

import pytest

from convgate import label
from convgate.set_c import RESULTS, names
from convgate.task import TASKS
from convgate.tables import load_labels
from tools.make_own import versions
from tools.settle_labels import pick


@pytest.mark.parametrize("task", names())
def test_every_wrong_solution_is_labelled_and_every_label_shown(task):
    verdicts = json.loads((RESULTS / "c_truth" / f"{task}.json").read_text(encoding="utf-8"))
    wrong = {attempt for attempt, one in verdicts.items() if one["verdict"] == "wrong"}
    labels = load_labels().get(task, {})
    assert {attempt for attempt, mistakes in labels.items() if mistakes} == wrong
    if not wrong:
        return
    evidence = json.loads((TASKS.parent / "labels" / f"{task}.evidence.json").read_text(encoding="utf-8"))
    kinds = {}
    for attempt, mistakes in labels.items():
        assert label.problem(mistakes) is None
        assert (evidence[attempt]["left"], evidence[attempt]["not_run"]) == (0, 0)
        assert [row["bug"] for row in evidence[attempt]["mistakes"]] == [mistake["bug"] for mistake in mistakes]
        assert all(row["alone"] or row["only"] for row in evidence[attempt]["mistakes"])
        for mistake in mistakes:
            assert kinds.setdefault(mistake["bug"], mistake["kind"]) == mistake["kind"]


def test_a_version_keeps_one_convention_mistake():
    mistakes = [{"bug": bug, "kind": kind, "edits": [[bug, bug.upper()]]}
                for bug, kind in (("a", "convention"), ("b", "logic"), ("c", "convention"))]
    evidence = {"mistakes": [{"bug": "a", "only": 3}, {"bug": "b", "only": 1}, {"bug": "c", "only": 0}]}
    assert versions("a b c", mistakes, evidence) == ({"a": "a B C"}, ["c"])


def test_a_correction_can_be_for_some_attempts_only():
    table = {("t", "old", ("02",)): "new", ("t", "other", None): "all"}
    assert pick(table, "t", "old", "02") == "new" and pick(table, "t", "old", "01") is None and pick(table, "t", "other", "09") == "all"

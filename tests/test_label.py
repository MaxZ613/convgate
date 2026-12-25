"""Repairs of set C's mistakes, and what they show."""
import pytest

from convgate import label
from convgate.runner import untrusted


def mistake(bug, *edits, **more):
    return {"bug": bug, "kind": "logic", "rule": "", "does": "", "unclear": "", "edits": [list(edit) for edit in edits]} | more


def test_repairs_are_made_in_order_and_must_fit_once():
    assert label.repaired("a + b", [mistake("one", ("a", "x")), mistake("two", ("x + b", "y"))]) == "y"
    for source in ("aa", "b"):
        with pytest.raises(ValueError, match="one: this text occurs"):
            label.repaired(source, [mistake("one", ("a", "x"))])


def test_labels_that_are_not_complete_are_refused():
    assert label.problem([mistake("one", ("a", "b"))]) is None
    assert label.problem([mistake("one")])
    assert label.problem([mistake("one", ("a", "b"), kind="other")])
    assert label.problem([mistake("one", ("a", "b")), mistake("one", ("c", "d"))]) == "the same bug twice in one attempt"


class FakeRuns:
    """Input n fails if the text still holds a letter that input n looks at."""
    everything = range(4)
    looks_at = ("a", "b", "ab", "")

    def failing(self, source, indexes):
        return {index for index in indexes if set(self.looks_at[index]) & set(source)}, 0


def test_each_mistake_is_shown_alone_and_as_the_only_one():
    found = label.evidence(FakeRuns(), "a b", [mistake("one", ("a", "x")), mistake("two", ("b", "y"))], [0, 1, 2])
    assert found["left"] == 0
    # input 2 needs both repairs, so one alone fixes a single failure, and one left makes two
    assert found["mistakes"] == [{"bug": "one", "alone": 1, "only": 2}, {"bug": "two", "alone": 1, "only": 2}]


def test_a_mistake_that_changes_nothing_shows_nothing():
    found = label.evidence(FakeRuns(), "a c", [mistake("one", ("a", "x")), mistake("no mistake", ("c", "z"))], [0, 2])
    assert found["mistakes"][1] == {"bug": "no mistake", "alone": 0, "only": 0}


def test_versions_are_run_as_untrusted_code(tmp_path, monkeypatch):
    class FakeTruth:
        inputs = ["p", "q", "r"]

        def failures(self, path):
            assert untrusted(path)
            return [type("F", (), {"index": n}) for n, data in enumerate(self.inputs) if data == "r"], 0

    monkeypatch.setattr(label, "Truth", lambda task: FakeTruth())
    runs = label.Runs("window_top", tmp_path)
    assert runs.failing("code", [1, 2]) == ({2}, 0)

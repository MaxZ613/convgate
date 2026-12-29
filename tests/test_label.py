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
    """Input n fails if the text still holds a letter that input n looks at. "h" hangs: nothing after input 0 is run."""
    everything = range(4)
    looks_at = ("a", "b", "ab", "")

    def failing(self, source, indexes):
        unknown = set(indexes[1:]) if "h" in source else set()
        return {index for index in indexes if set(self.looks_at[index]) & set(source)} - unknown, unknown


def shown(source, mistakes, failed):
    found = label.evidence(FakeRuns(), source, mistakes, failed)
    return found["left"], [(row["bug"], row["alone"], row["breaks"], row["only"]) for row in found["mistakes"]]


def test_each_mistake_is_shown_alone_and_as_the_only_one():
    # input 2 needs both repairs, so one alone fixes a single failure, and one left makes two
    assert shown("a b", [mistake("one", ("a", "x")), mistake("two", ("b", "y"))], [0, 1, 2]) == (
        0, [("one", 1, 0, 2), ("two", 1, 0, 2)])


def test_a_mistake_that_changes_nothing_shows_nothing_even_if_failures_are_left():
    nothing = mistake("no mistake", ("c", "z"))
    assert shown("a c", [mistake("one", ("a", "x")), nothing], [0, 2])[1][1] == ("no mistake", 0, 0, 0)
    assert shown("a b c", [mistake("one", ("a", "x")), nothing], [0, 1, 2]) == (2, [("one", 1, 0, 1), ("no mistake", 0, 0, 0)])


def test_a_repair_that_hangs_or_breaks_something_is_no_proof():
    assert shown("b", [mistake("hangs", ("b", "h"))], [1, 2]) == (0, [("hangs", 0, 0, 0)])
    assert shown("b", [mistake("moves it", ("b", "a"))], [1, 2]) == (2, [("moves it", 1, 1, 1)])


def test_versions_are_run_as_untrusted_code(tmp_path, monkeypatch):
    class FakeTruth:
        inputs = ["p", "q", "r", "s"]

        def failures(self, path):
            assert untrusted(path)
            return [type("F", (), {"index": n}) for n, data in enumerate(self.inputs) if data == "r"], 1

    monkeypatch.setattr(label, "Truth", lambda task, n: FakeTruth())
    runs = label.Runs("window_top", tmp_path)
    assert runs.failing("code", [1, 2, 3]) == ({2}, {3})

"""The check on whether the review hid a benefit: which graders it scores, and how the places are put together."""
import subprocess

from convgate import before_review, two
from convgate.task import TASKS

LEAP = TASKS / "utc_days"


def has_history():
    return subprocess.run(["git", "cat-file", "-e", f"{before_review.AS_WRITTEN}^{{commit}}"], capture_output=True).returncode == 0


def test_the_review_changed_stock_expiry_with_bugs_and_left_the_other_alone():
    if not has_history():
        import pytest
        pytest.skip("needs the git history")
    assert before_review.as_written("stock_expiry", "with").read_text(encoding="utf-8") != \
        (TASKS / "stock_expiry" / "two" / "with" / "properties.py").read_text(encoding="utf-8")
    assert before_review.as_written("stock_expiry", "without") is None


def test_the_same_properties_give_the_same_places_as_part_2():
    path = sorted((LEAP / "wrong" / "b").glob("*.py"))[0]
    frozen = LEAP / "two" / "with" / "properties.py"
    seeds = range(1001, 1004)
    assert before_review.places(LEAP, path, frozen, seeds) == two.places(LEAP, path, "with", "edge", seeds)


def test_only_set_a_scores_the_frozen_graders_too():
    changed = {"utc_days": {"with": "old.py"}}
    assert set(before_review.graders("b", "utc_days", changed)) == {"with_before"}
    assert set(before_review.graders("a", "utc_days", changed)) == {"with_before", "with_edge", "without_edge"}
    assert before_review.graders("b", "window_top", changed) == {}


def test_a_grader_the_review_left_alone_keeps_its_places():
    row = {"task": "t", "solution": "s", "naive_rejects": False, "first": {"with_edge": [3], "without_edge": [5]}}
    before = [{"task": "t", "solution": "s", "first": {"with_before": [1]}}]
    first = before_review.with_before([row], before, {"t": {"with": "old.py"}})[0]["first"]
    assert (first["with_before"], first["without_before"], first["with_edge"]) == ([1], [5], [3])

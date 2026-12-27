"""Made-up bugs as a gauge, and stacked mistakes: small cases worked out by hand."""
import pytest

from convgate import gauge


def row(solution, *places, rejected=False, task="t"):
    return {"task": task, "solution": solution, "bug": solution.split("__")[-1], "naive_rejects": rejected, "first": {} if rejected else {"edge": list(places)}}


def test_ranks_share_ties_and_correlation_has_the_right_sign():
    assert gauge.ranks([5, 1, 5, 0]) == [3.5, 2, 3.5, 1]
    assert gauge.spearman([(1, 10), (2, 20), (3, 90)]) == pytest.approx(1)
    assert gauge.spearman([(1, 9), (2, 5), (3, 1)]) == pytest.approx(-1)
    assert gauge.spearman([(1, 9), (1, 5)]) is None


def test_the_order_counts_only_pairs_that_differ_in_both():
    made = {"x": {"t": 0.1}, "y": {"t": 0.2}, "z": {"t": 0.2}}
    real = {"x": {"t": 0.0}, "y": {"t": 0.5}, "z": {"t": 0.0}}
    assert gauge.pairs(made, real, "t") == [True]  # x and z are level in truth, y and z on the gauge
    assert gauge.undecided(made, real, ["t"]) == 1  # y and z
    assert gauge.order(made, {"x": {"t": 1}, "y": {"t": 0}, "z": {"t": 0}}, ["t"]) == 0


def test_the_gauge_is_compared_with_guessing_the_other_tasks_mean():
    assert gauge.misses({"a": 0.1, "b": 0.3}, {"a": 0.0, "b": 0.4}, ["a", "b"]) == pytest.approx((0.1, 0.4))


def test_stacked_mistakes_are_caught_as_soon_as_one_is():
    both = gauge.stacked([row("1__a", 3, None, None), row("1__b", 7, 2, None)], "edge")
    assert both["first"]["edge"] == [3, 2, None]
    assert gauge.stacked([row("1__a", 3), row("1__b", rejected=True)], "edge")["naive_rejects"]


def test_passing_falls_over_the_same_attempts():
    rows = [row("1__a", 30, 0), row("1__b", 0, 30), row("1__c", 30, 30), row("2__a", 30, 30)]  # attempt 2 has too few
    found, attempts = gauge.falling(rows, "edge", 20)
    assert attempts == 1
    assert found[1]["t"] == pytest.approx(4 / 6) and found[2]["t"] == pytest.approx(2 / 6) and found[3]["t"] == 0


def test_the_shortcut_is_checked_against_whole_solutions():
    own = [row("1__a", 30, 0), row("1__b", 30, 30), row("2__a", 30, 30), row("3__a", 30, 30), row("3__b", rejected=True)]
    whole = [row("1", 0, 0), row("2", 30, 30), row("3", rejected=True)]
    labels = {"t": {"1": [{"bug": "a"}, {"bug": "b"}], "2": [{"bug": "a"}, {"bug": "other"}], "3": [{"bug": "a"}, {"bug": "b"}]}}
    n, verdicts, over, under = gauge.shortcut(whole, own, labels, "edge", 20)
    assert (n, over, under) == (2, 1, 0)  # attempt 2 has a mistake that was never scored on its own
    assert gauge.same_place(whole, own, labels, "edge") == (1, 2, 1, 1, 0)  # attempt 3 never gets past the examples


def test_halves_find_a_perfect_gauge():
    real = [row(f"1__{bug}", *([30] * n + [0] * (4 - n)), task=f"t{n}") for n in range(5) for bug in "abcd"]
    made = [row(bug, *([30] * n + [0] * (4 - n)), task=f"t{n}") for n in range(5) for bug in "xyz"]
    half, bugs, spread, tasks = gauge.halves(made, real, 20, ("edge",))
    assert (half, bugs, tasks) == (pytest.approx(1), pytest.approx(1), 5) and spread == pytest.approx((0, 0))


def test_only_mistakes_past_the_examples_if_asked():
    rows = [row("1__a", 30), row("1__b", 0), row("1__c", rejected=True)]
    assert gauge.falling(rows, "edge", 20, most=2, past_examples=True)[0][1]["t"] == pytest.approx(1 / 2)
    assert gauge.falling(rows, "edge", 20, most=2)[0][1]["t"] == pytest.approx(1 / 3)


def test_every_listed_match_names_a_real_mistake_and_a_made_up_bug():
    made = {(one["task"], one["solution"]) for one in gauge.load("b")}
    real = {(one["task"], one["bug"]) for one in gauge.on_their_own(gauge.load("c_own", gauge.OLD["c_own"]))}
    for kind, count in (("same", 25), ("near", 17)):
        found = gauge.matches(kind)
        assert found[0] <= real and found[1] <= made and len(found[0]) == count
    assert len(gauge.without(gauge.load("b"), gauge.matches("same")[1])) == len(made) - len(gauge.matches("same")[1])

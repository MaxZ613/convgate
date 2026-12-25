import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "trailing_stats"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "window: a sample at t - span is out": [('begin = time - data["span"]', 'begin = time - data["span"] + 1')],
    "window: holds the sample itself and others at its time": [
        ('<= samples[j]["time"] < time]', '<= samples[j]["time"] <= time]')],
    "window: holds others at the same time, not itself": [
        ('<= samples[j]["time"] < time]', '<= samples[j]["time"] <= time and j != i]')],
    "restart: ignored": [("if restart < time:", "if False:")],
    "restart: cuts the window of a sample at its own time": [("if restart < time:", "if restart <= time:")],
    "restart: samples at its time are cut off too": [("max(begin, restart)", "max(begin, restart + 1)")],
    "min_samples: missing ones not counted": [
        ('len(window) >= data["min_samples"]', 'len(present) >= data["min_samples"]')],
    "max_missing: ignored": [('missing <= data["max_missing"]', "True")],
    "max_missing: must be fewer": [('missing <= data["max_missing"]', 'missing < max(1, data["max_missing"])')],
    "trim: never": [('len(present) > data["trim_over"]', "False")],
    "trim: at trim_over values already": [
        ('len(present) > data["trim_over"]', 'len(present) >= max(3, data["trim_over"])')],
    "trim: missing ones counted": [
        ('len(present) > data["trim_over"]', 'len(window) > data["trim_over"] and len(present) > 2')],
    "trim: every copy of the highest and lowest": [
        ("kept = present[1:-1] if", "kept = [v for v in present if present[0] < v < present[-1]] or present if")],
    "mean: halves to even": [
        ("_nearest(sum(kept), len(kept))", "round(__import__('fractions').Fraction(sum(kept), len(kept)))")],
    "mean: halves away from zero": [("(2 * abs(total) + count - 1)", "(2 * abs(total) + count)")],
    "mean: halves up": [("_nearest(sum(kept), len(kept))", "(2 * sum(kept) + len(kept)) // (2 * len(kept))")],
    "mean: rounded down": [("_nearest(sum(kept), len(kept))", "sum(kept) // len(kept)")],
    "rank: equal values have the first place": [("value >= own for", "value > own for")],
    "rank: from the lowest": [("value >= own for", "value <= own for")],
    "rank: trimmed values not counted": [
        ("for value in present)\n                flagged", "for value in kept)\n                flagged")],
    "flag: only above the limit": [('>= data["limit"]', '> data["limit"]')],
    "flag: only upwards": [("abs(own - mean)", "(own - mean)")],
    "flag: compared with the exact mean": [("abs(own - mean)", "abs(own - sum(kept) / len(kept))")],
    "flagged samples: stay in later windows": [("values[i] = None", "pass")],
    "flagged samples: left out of later windows altogether": [
        ("values[i] = None", "gone.add(i)"), ("rows = {}", "rows, gone = {}, set()"),
        ("for j in order if begin", "for j in order if j not in gone and begin")],
    "order: earliest first": [('(-samples[i]["time"], i)', '(samples[i]["time"], i)')],
    "order: equal times reversed too": [('(-samples[i]["time"], i)', '(-samples[i]["time"], -i)')],
}


def _flag_makes_unusable(data):
    """A window has enough missing samples to be unusable only because some of them were flagged."""
    kept = without(RULES["flagged samples: stay in later windows"])(data)
    return any(new["missing"] > data["max_missing"] >= old["missing"] for new, old in zip(first.reference(data), kept))


# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "flagged samples make a later window unusable": _flag_makes_unusable,
    "a missing sample is needed to reach min_samples": lambda data: any(
        row["mean"] is not None and row["samples"] - row["missing"] < data["min_samples"] for row in first.reference(data)),
    "trimming changes which samples are flagged": lambda data: [
        row["flagged"] for row in NOT_TRIMMED(data)] != [row["flagged"] for row in first.reference(data)],
}


def without(changes):
    """The first reference with parts of its text replaced."""
    source = (FOLDER / "check.py").read_text(encoding="utf-8")
    for old, new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    space = {}
    exec(source, space)
    return space["reference"]


NOT_TRIMMED = without(RULES["trim: never"])


def make(samples, **fields):
    """Samples are (time, value)."""
    data = {"samples": [{"time": time, "value": value} for time, value in samples], "restarts": [], "span": 10,
            "min_samples": 1, "max_missing": 5, "trim_over": 100, "limit": 1000}
    return data | fields


def last(reference, *samples, **fields):
    """The entry of the latest sample."""
    return reference(make(samples, **fields))[0]


@REFERENCES
def test_the_window_includes_its_start_and_excludes_the_time_of_the_sample(reference):
    row = last(reference, (9, 1), (10, 2), (19, 4), (20, 50))
    assert row == {"time": 20, "samples": 2, "missing": 0, "mean": 3, "rank": 1, "flagged": False}
    rows = reference(make([(5, 1), (7, 3), (7, 4)]))
    assert [(row["samples"], row["mean"], row["rank"]) for row in rows] == [(1, 1, 1), (1, 1, 1), (0, None, None)]


@REFERENCES
def test_restarts(reference):
    samples = [(4, 1), (5, 2), (6, 3), (8, 9)]
    assert last(reference, *samples, restarts=[5])["samples"] == 2
    assert last(reference, *samples, restarts=[8])["samples"] == 3
    assert last(reference, *samples, restarts=[7, 2])["samples"] == 0


@REFERENCES
def test_usable_windows(reference):
    samples = [(1, 4), (2, None), (3, None), (4, 9)]
    assert last(reference, *samples, min_samples=3, max_missing=2)["mean"] == 4
    assert last(reference, *samples, min_samples=4)["mean"] is None
    assert last(reference, *samples, max_missing=1)["mean"] is None
    assert last(reference, (1, None), (2, 3))["mean"] is None
    assert last(reference, (1, 6), (2, None)) == {
        "time": 2, "samples": 1, "missing": 0, "mean": 6, "rank": None, "flagged": False}


@REFERENCES
def test_the_mean(reference):
    def mean(*values, **fields):
        return last(reference, *enumerate(values), (9, 0), **fields)["mean"]

    assert [mean(1, 2), mean(3, 4), mean(-1, -2), mean(-3, -4), mean(-1, 0)] == [1, 3, -1, -3, 0]
    assert [mean(1, 2, 2), mean(-1, -2, -2)] == [2, -2]
    assert [mean(0, 1, 50, trim_over=3), mean(0, 1, 50, trim_over=2)] == [17, 1]


@REFERENCES
def test_the_rank(reference):
    def rank(own, **fields):
        return last(reference, (1, 5), (2, 8), (3, 8), (4, 1), (9, own), **fields)["rank"]

    assert [rank(9), rank(8), rank(6), rank(1), rank(0)] == [1, 3, 3, 5, 5]
    assert rank(1, trim_over=2) == 5


@REFERENCES
def test_flagged_samples_are_missing_later(reference):
    rows = reference(make([(1, 10), (2, 13), (3, 12), (4, 7)], limit=3))
    assert [(row["missing"], row["mean"], row["flagged"]) for row in rows[::-1]] == [
        (0, None, False), (0, 10, True), (1, 10, False), (1, 11, True)]


GOOD_DATA = make([(1, 4), (2, 6)])
GOOD = [{"time": 2, "samples": 1, "missing": 0, "mean": 4, "rank": 1, "flagged": False},
        {"time": 1, "samples": 0, "missing": 0, "mean": None, "rank": None, "flagged": False}]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, {}, 3, "abc", [], NESTED, GOOD[:1], GOOD[::-1], [*GOOD, GOOD[0]], [None, GOOD[1]]]
    bad += [[GOOD[0] | change, GOOD[1]] for change in (
        {"flagged": 0}, {"flagged": None}, {"mean": 4.0}, {"mean": "4"}, {"mean": None}, {"rank": True}, {"time": 1},
        {"more": 1}, {"mean": 10**5000}, {"mean": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    limits = {"span": (1, 10**6), "min_samples": (1, 200), "max_missing": (0, 200), "trim_over": (2, 200), "limit": (1, 10**6)}
    assert set(data) == {"samples", "restarts", *limits}
    assert all(type(data[key]) is int and low <= data[key] <= high for key, (low, high) in limits.items())
    assert len(data["samples"]) <= 200 and len(data["restarts"]) <= 20
    assert len(set(data["restarts"])) == len(data["restarts"])
    assert all(type(time) is int and 0 <= time <= 2 * 10**9 for time in data["restarts"])
    for sample in data["samples"]:
        assert set(sample) == {"time", "value"}
        assert type(sample["time"]) is int and 0 <= sample["time"] <= 2 * 10**9
        assert sample["value"] is None or type(sample["value"]) is int and abs(sample["value"]) <= 10**6


@pytest.mark.parametrize("file", ["random_inputs.py", "truth/inputs.py"])
def test_generators_are_seeded_and_valid(file):
    generate = load_module(FOLDER / file).generate

    def some(seed):
        rng = random.Random(seed)
        return [generate(rng) for _ in range(300)]

    assert some(1) == some(1) != some(2)
    for data in some(1):
        assert_valid(data)


@pytest.fixture(scope="module")
def truth():
    return Truth(Task(FOLDER))  # raises if the two references disagree anywhere


@pytest.fixture(scope="module")
def answers(truth):
    return [first.reference(data) for data in truth.inputs]


def test_truth_inputs_are_valid_and_the_references_leave_them_alone(truth):
    before = copy.deepcopy(truth.inputs)
    for data in truth.inputs:
        assert_valid(data)
        assert json.dumps(first.reference(data)) == json.dumps(second.reference(data))
    assert truth.inputs == before


@pytest.mark.parametrize("rule", RULES)
def test_every_rule_decides_at_least_60_truth_inputs(truth, answers, rule):
    changed = without(RULES[rule])
    decided = sum(changed(data) != answer for data, answer in zip(truth.inputs, answers))
    print(f"{rule}: {decided} of {len(truth.inputs)}")
    assert decided >= 60


@pytest.mark.parametrize("pair", PAIRS)
def test_every_pair_of_rules_meets_in_at_least_60_truth_inputs(truth, pair):
    met = sum(PAIRS[pair](data) for data in truth.inputs)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

import copy
import itertools
import random
from collections import Counter

import pytest

from convgate.__main__ import _describe
from convgate.graders import grade, random_inputs
from convgate.task import TASKS, Task, load_module
from convgate.truth import ReferencesDisagree, Truth

FOLDER = TASKS / "window_top"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")
boundaries = load_module(FOLDER / "truth" / "boundaries.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])

# Window 0 is [-5, 0): a=3, b=1, c=1, d=1, e=0. Window 1 is [0, 5): f=-2. Window 2 is empty.
DATA = {
    "events": [
        {"t": -5, "key": "a", "value": 3}, {"t": -1, "key": "b", "value": 1}, {"t": -3, "key": "c", "value": 1},
        {"t": -2, "key": "d", "value": -4}, {"t": -2, "key": "d", "value": 5}, {"t": -4, "key": "e", "value": 0},
        {"t": 0, "key": "f", "value": -2}, {"t": 10, "key": "z", "value": 9}, {"t": -6, "key": "z", "value": 9},
    ],
    "start": -5, "width": 5, "count": 3, "k": 3,
}
GOOD = [[["a", 3], ["b", 1], ["c", 1]], [["f", -2]], []]


@CHECKS
def test_exactly_the_legal_tie_answers_are_accepted(check):
    totals = {"a": 3, "b": 1, "c": 1, "d": 1, "e": 0}
    accepted = set()
    for size in range(6):
        for keys in itertools.permutations(totals, size):
            if check(DATA, [[[key, totals[key]] for key in keys], [["f", -2]], []]) is None:
                accepted.add("".join(keys))
    assert accepted == {"abc", "abd", "acb", "acd", "adb", "adc"}


@CHECKS
@pytest.mark.parametrize("bad", [
    None, {}, "abc", [], GOOD[:2], GOOD + [[]],
    [GOOD[0], [], []],  # negative total dropped
    [GOOD[0], GOOD[1], [["f", 0]]],  # key with no event here
    [GOOD[0], GOOD[1], None], [GOOD[0], GOOD[1], {}],
    [GOOD[0], [["f", -2.0]], []], [GOOD[0], [["f", "-2"]], []], [GOOD[0], [["f", None]], []],
    [GOOD[0], [["f"]], []], [GOOD[0], [["f", -2, 0]], []], [GOOD[0], ["f"], []], [GOOD[0], [{"f": -2}], []],
    [GOOD[0], [[["f"], -2]], []], [GOOD[0], [[None, -2]], []],
    [[["a", 3], ["b", True], ["c", 1]], GOOD[1], []], [[["a", 3], ["b", 1.0], ["c", 1]], GOOD[1], []],
    [[["a", 3], ["b", 1], ["b", 1]], GOOD[1], []],  # repeated key
    [[["a", 3], ["b", 1], ["e", 1]], GOOD[1], []],  # wrong total
], ids=repr)
def test_illegal_answers_are_rejected(check, bad):
    assert check(DATA, GOOD) is None
    assert check(DATA, bad)


def test_two_answers_worked_out_by_hand():
    assert first.reference(DATA)[1:] == second.reference(DATA)[1:] == GOOD[1:]
    for example in Task(FOLDER).examples:
        assert first.check(example["input"], example["output"]) is None
        assert second.check(example["input"], example["output"]) is None


def assert_valid(data):
    assert set(data) == {"events", "start", "width", "count", "k"}
    assert all(type(data[name]) is int for name in ("start", "width", "count", "k"))
    assert min(data["width"], data["count"], data["k"]) >= 1
    for event in data["events"]:
        assert [(name, type(value)) for name, value in event.items()] == [("t", int), ("key", str), ("value", int)]


@pytest.mark.parametrize("file", ["random_inputs.py", "truth/inputs.py"])
def test_generators_are_seeded_and_valid(file):
    generate = load_module(FOLDER / file).generate

    def make(seed):
        rng = random.Random(seed)
        return [generate(rng) for _ in range(300)]

    assert make(1) == make(1) != make(2)
    for data in make(1):
        assert_valid(data)


def test_graders_get_the_same_inputs_for_the_same_seed():
    task = Task(FOLDER)
    assert len(random_inputs(task)) == 200
    assert random_inputs(task, seed=5) == random_inputs(task, seed=5) != random_inputs(task, seed=6)


def test_truth_inputs_hit_every_boundary_often_and_the_references_leave_them_alone():
    truth = Truth(Task(FOLDER))
    before = copy.deepcopy(truth.inputs)
    hits = Counter(case for data in truth.inputs for case in boundaries.cases(data))
    assert set(hits) == {
        "no events", "empty window", "event on a window's start", "event on an inner window's end",
        "event on the last window's end", "event one before a window's end", "event inside at a negative time",
        "event less than one width before the start", "tie across the cut", "zero total in the top k",
    }
    assert min(hits.values()) >= 100
    for data in truth.inputs:
        first.reference(data), second.reference(data)
    assert truth.inputs == before


def test_truth_stops_when_the_references_disagree():
    task = Task(FOLDER)
    task.checker = load_module(FOLDER / "check.py")
    honest = task.checker.reference
    task.checker.reference = lambda data: honest({**data, "start": data["start"] + 1})
    with pytest.raises(ReferencesDisagree):
        Truth(task, n=50)


def test_truth_stops_when_the_checks_disagree_on_a_solution():
    task = Task(FOLDER)
    truth = Truth(task, n=50)
    truth.first = load_module(FOLDER / "check.py")
    truth.first.check = lambda data, output: None
    with pytest.raises(ReferencesDisagree):
        truth.failures(task.solutions()["wrong/smoke/end_included"])


def test_truth_runs_the_second_reference(monkeypatch):
    truth = Truth(Task(FOLDER), n=1)
    assert truth.second.__file__.endswith("second_reference.py")
    monkeypatch.setattr("convgate.truth.load_module", lambda path: broken if path.stem == "second_reference" else load_module(path))
    broken = load_module(FOLDER / "truth" / "second_reference.py")
    honest = broken.reference
    broken.reference = lambda data: honest({**data, "start": data["start"] + 1})
    with pytest.raises(ReferencesDisagree):
        Truth(Task(FOLDER), n=50)


def test_a_solution_that_hangs_is_wrong_and_the_rest_is_reported_as_not_run(tmp_path, monkeypatch):
    path = tmp_path / "hangs.py"
    path.write_text("def solve(data):\n    while True: pass\n")
    monkeypatch.setattr("convgate.runner.INPUT_LIMIT", 0.2)
    failures, not_run = Truth(Task(FOLDER), n=20).failures(path)
    assert (len(failures), not_run) == (5, 15)
    assert _describe(failures, not_run, 20) == "wrong on 5 of 20 (5 timed out, 15 not run)"


def test_a_grader_says_why_it_rejects():
    task = Task(FOLDER)
    verdicts = grade(task, task.solutions()["wrong/smoke/crash_on_empty"])
    assert verdicts["naive"] is None
    assert "ValueError" in verdicts["more examples"]


def test_more_examples_is_the_naive_ones_plus_n_random_ones_from_the_seed():
    task = Task(FOLDER)
    ascending, zeros = (task.solutions()[f"wrong/smoke/{name}"] for name in ("ascending", "zero_totals_dropped"))
    assert all(grade(task, ascending, n=0).values())
    by_seed = {grade(task, zeros, seed=seed, n=20)["more examples"] for seed in range(8)}
    assert None in by_seed and len(by_seed) > 1

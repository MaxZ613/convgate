import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "sensor_rollup"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "interval ends: start in, end out": [
        ('(reading["time"] - data["start"] - 1) //', '(reading["time"] - data["start"]) //')],
    "label: the start": [('data["start"] + (i + 1) * data["width"]', 'data["start"] + i * data["width"]')],
    "resends: first received wins": [
        ('reading["received"] > rival["received"]', 'reading["received"] < rival["received"]')],
    "received together: last in the list wins": [
        ('reading["received"] > rival["received"]', 'reading["received"] >= rival["received"]')],
    "suspect: removed before the selection": [
        ('in data["readings"]:', 'in [r for r in data["readings"] if not r["suspect"]]:')],
    "suspect: not removed": [('if not reading["suspect"]', "")],
    "median: mean of the middle two": [
        ("value, filled = sorted(inside)[(len(inside) - 1) // 2], 0",
         "value, filled = (sorted(inside)[(len(inside) - 1) // 2] + sorted(inside)[len(inside) // 2]) / 2, 0\n"
         "            value = int(value) if value == int(value) else value")],  # so that only the number counts
    "median: upper middle": [("(len(inside) - 1) // 2", "len(inside) // 2")],
    "fill: no limit": [('filled > data["max_fill"]', "False")],
    "fill: none": [('filled > data["max_fill"]', "True")],
    "fill: long gaps not at all": [
        ('if filled > data["max_fill"]:',
         'if next((n for n, v in enumerate(values[i:]) if v), len(values) - i) + filled - 1 > data["max_fill"]:')],
    "summary: filled values included": [
        ("        if value is not None:\n",
         "        if value is not None and not inside:\n            measured.append(value)\n        if value is not None:\n")],
    "percentile: rounded down": [
        ('position = (data["percentile"] * len(measured) + 99) // 100',
         'position = max(1, data["percentile"] * len(measured) // 100)')],
    "percentile: rounded index of n - 1": [
        ('position = (data["percentile"] * len(measured) + 99) // 100',
         'position = round(data["percentile"] * (len(measured) - 1) / 100) + 1')],
    "alarm on: only above": [('value >= data["alarm_on"]', 'value > data["alarm_on"]')],
    "alarm off: at the limit too": [('value >= data["alarm_off"]', 'value > data["alarm_off"]')],
    "alarm off: below alarm_on": [('value >= data["alarm_off"]', 'value >= data["alarm_on"]')],
    "alarm: ended by an interval without a value": [
        ('        label = data["start"]', '        else:\n            alarm = False\n        label = data["start"]')],
}


def _suspect_resend(data):
    used = {}
    for reading in data["readings"]:
        rival = used.get(reading["time"])
        if rival is None or reading["received"] > rival["received"]:
            used[reading["time"]] = reading
    return any(used[r["time"]]["suspect"] and not r["suspect"] for r in data["readings"])


# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "a suspect reading replaces a good one": _suspect_resend,
    "an alarm carries on over an interval without a value": lambda data: any(
        row["value"] is None and row["alarm"] for row in first.reference(data)["intervals"]),
    "filling stops at the limit, after a filled interval": lambda data: any(
        a["readings"] == 0 and a["value"] is not None and b["value"] is None
        for a, b in zip(first.reference(data)["intervals"], first.reference(data)["intervals"][1:])),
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


def make(readings, start=0, width=10, count=2, **fields):
    """Readings are (time, value), (time, value, received) or (time, value, received, suspect)."""
    rows = []
    for time, value, *rest in readings:
        received, suspect = (*rest, *(time, False)[len(rest):])
        rows.append({"time": time, "received": received, "value": value, "suspect": suspect})
    fields = {"max_fill": 1, "percentile": 50, "alarm_on": 100, "alarm_off": 50} | fields
    return {"readings": rows, "start": start, "width": width, "count": count} | fields


def values(reference, *args, **fields):
    return [row["value"] for row in reference(make(*args, **fields))["intervals"]]


@REFERENCES
def test_intervals_exclude_their_start_and_include_their_end(reference):
    data = make([(0, 1), (10, 2), (11, 3), (20, 4), (21, 5)])
    assert [(row["label"], row["readings"], row["value"]) for row in reference(data)["intervals"]] == [(10, 1, 2), (20, 2, 3)]


@REFERENCES
def test_resends_and_suspect_readings(reference):
    def one(*readings):
        return values(reference, readings, count=1)

    assert one((5, 1, 8), (5, 2, 9), (5, 3, 7)) == [2]
    assert one((5, 1, 9), (5, 2, 9), (5, 3, 7)) == [1]
    assert one((5, 1, 8), (5, 2, 9, True)) == [None]
    assert one((5, 1, 8, True), (5, 2, 9)) == [2]
    assert one((5, 1, 9, True), (5, 2, 9)) == [None]


@REFERENCES
def test_fill_and_summary(reference):
    data = make([(15, 7), (55, 1), (56, 9), (57, 4), (58, 5)], count=7, max_fill=2, percentile=51)
    assert [row["value"] for row in reference(data)["intervals"]] == [None, 7, 7, 7, None, 4, 4]
    assert reference(data)["summary"] == 7
    assert reference(data | {"percentile": 50})["summary"] == 4
    assert reference(make([]))["summary"] is None


@REFERENCES
def test_the_alarm(reference):
    def alarms(*readings, count):
        data = make(readings, count=count, max_fill=0, alarm_on=5, alarm_off=2)
        return "".join("01"[row["alarm"]] for row in reference(data)["intervals"])

    assert alarms((5, 4), (15, 5), (25, 2), (35, 1), (45, 4), count=5) == "01100"
    assert alarms((5, 5), (25, 3), count=4) == "1111"


GOOD_DATA = make([(5, 1), (15, 3)])
GOOD = {"intervals": [{"label": 10, "readings": 1, "value": 1, "alarm": False},
                      {"label": 20, "readings": 1, "value": 3, "alarm": False}], "summary": 1}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    row = GOOD["intervals"][0]
    bad = [None, [], 3, "abc", {}, NESTED, GOOD["intervals"], GOOD | {"summary": None}, GOOD | {"summary": 1.0},
           GOOD | {"summary": True}, GOOD | {"extra": 1}, GOOD | {"intervals": GOOD["intervals"][:1]},
           GOOD | {"intervals": GOOD["intervals"][::-1]}, GOOD | {"intervals": None}, GOOD | {"summary": 10**5000}]
    bad += [GOOD | {"intervals": [row | change, GOOD["intervals"][1]]} for change in (
        {"alarm": 0}, {"alarm": None}, {"value": 1.0}, {"value": "1"}, {"value": None}, {"readings": True}, {"label": 0},
        {"more": 1}, {"value": 10**5000}, {"value": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"readings", "start", "width", "count", "max_fill", "percentile", "alarm_on", "alarm_off"}
    assert all(type(data[key]) is int for key in data if key != "readings")
    assert 0 <= data["start"] <= 2 * 10**9 and 1 <= data["width"] <= 86400 and 1 <= data["count"] <= 100
    assert 0 <= data["max_fill"] <= 100 and 1 <= data["percentile"] <= 100
    assert -(10**6) <= data["alarm_off"] <= data["alarm_on"] <= 10**6
    assert len(data["readings"]) <= 200
    for reading in data["readings"]:
        assert set(reading) == {"time", "received", "value", "suspect"} and type(reading["suspect"]) is bool
        assert all(type(reading[key]) is int for key in ("time", "received", "value"))
        assert 0 <= reading["time"] <= reading["received"] <= 2 * 10**9 and abs(reading["value"]) <= 10**6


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


def test_truth_inputs_are_valid_and_the_references_leave_them_alone(truth):
    before = copy.deepcopy(truth.inputs)
    for data in truth.inputs:
        assert_valid(data)
        assert json.dumps(first.reference(data)) == json.dumps(second.reference(data))
    assert truth.inputs == before


@pytest.mark.parametrize("rule", RULES)
def test_every_rule_decides_at_least_60_truth_inputs(truth, rule):
    changed = without(RULES[rule])
    decided = sum(first.check(data, changed(data)) is not None for data in truth.inputs)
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

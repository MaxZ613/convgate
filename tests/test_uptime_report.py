import copy
import json
import random
from datetime import datetime, timedelta

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "uptime_report"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "reports: end left out": [('_minute(report["end"]) + 1', '_minute(report["end"])')],
    "quorum: any probe is enough": [(">= quorum", ">= 1")],
    "quorum: reports counted, not probes": [
        ("sum(number > 0 for number in covering.values())", "sum(covering.values())")],
    "quorum: more than quorum": [(">= quorum", "> quorum")],
    "join: never": [('data["quorum"]), data["join_gap"])', 'data["quorum"]), 0)')],
    "join: only below join_gap": [
        ('data["quorum"]), data["join_gap"])', 'data["quorum"]), max(0, data["join_gap"] - 1))')],
    "join: minutes between are not down": [
        ("down = _cut(incidents, first, last)",
         "down = [part for a, b in _cut(incidents, first, last)"
         ' for part in _cut(_bad_stretches(data["reports"], data["quorum"]), a, b)]')],
    "short: kept": [('end - start >= data["min_length"]', "True")],
    "short: exactly min_length discarded too": [('end - start >= data["min_length"]', 'end - start > data["min_length"]')],
    "short: discarded before joining": [
        ('_merged(_bad_stretches(data["reports"], data["quorum"]), data["join_gap"])',
         '_merged([(a, b) for a, b in _bad_stretches(data["reports"], data["quorum"])'
         ' if b - a >= data["min_length"]], data["join_gap"])')],
    "short: length without the excused minutes": [
        ("    rows, service_sum, down_sum = [], 0, 0",
         "    incidents = [(a, b) for a, b in incidents"
         ' if b - a - _size(_cut(windows, a, b)) >= data["min_length"]]\n'
         "    rows, service_sum, down_sum = [], 0, 0")],
    "maintenance: end included": [('_minute(window["end"])))', '_minute(window["end"]) + 1))')],
    "notice: not checked": [('>= data["notice"] * 60', ">= 0")],
    "notice: exactly notice is too late": [('>= data["notice"] * 60', '> data["notice"] * 60')],
    "allowance: no limit": [("allowance):\n    \"\"\"The excused", "_):\n    allowance = 10**6\n    \"\"\"The excused")],
    "allowance: for the whole report": [
        ("        down = _cut(incidents, first, last)",
         '        data = data | {"allowance": data["allowance"] - _size(excused)}\n'
         "        down = _cut(incidents, first, last)")],
    "allowance: nothing excused if there is more": [
        ("        if left > 0:", "        if _size(_cut(windows, first, last)) <= allowance:")],
    "service time: all minutes of the month": [
        ("service = last - first - _size(excused)", "service = last - first")],
    "excused minutes are down time too": [
        (" - sum(_size(_cut(down, start, end)) for start, end in excused)", "")],
    "availability: rounded to the nearest": [
        ("(service - down) * 100_000 // service", "(2 * (service - down) * 100_000 + service) // (2 * service)")],
    "incidents: counted in every month they touch": [
        ("sum(first <= start < last for start, _ in incidents)", "len(down)")],
    "incidents: wholly excused ones not counted": [
        ("sum(first <= start < last for start, _ in incidents)",
         "sum(first <= a < last and b - a > sum(_size(_cut([(a, b)], c, d)) for c, d in excused) for a, b in incidents)")],
    "overall: mean of the months": [
        ('"overall": _availability(service_sum, down_sum)',
         '"overall": (lambda known: sum(known) // len(known) if known else None)'
         '([row["availability"] for row in rows if row["availability"] is not None])')],
}

# Rules that affect each other: {the case in words: two changes from above}
PAIRS = {
    "joining and the minimum length": ("join: never", "short: exactly min_length discarded too"),
    "last minute of a report and joining": ("reports: end left out", "join: only below join_gap"),
    "late windows and the allowance": ("notice: not checked", "allowance: no limit"),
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


def make(reports=(), windows=(), **fields):
    """Reports are "a 10:00 10:05" on 2025-03-05, windows are "10:00 11:00" plus the hours of notice."""
    day = "2025-03-05 "
    rows = [dict(zip(("probe", "start", "end"), (p, day + a, day + b))) for p, a, b in map(str.split, reports)]
    planned = []
    for a, b, hours in map(str.split, windows):
        announced = datetime.strptime(day + a, "%Y-%m-%d %H:%M") - timedelta(hours=float(hours))
        planned.append({"start": day + a, "end": day + b, "announced": announced.strftime("%Y-%m-%d %H:%M")})
    return {"first_month": "2025-03", "months": 1, "reports": rows, "quorum": 1, "join_gap": 0, "min_length": 0,
            "maintenance": planned, "notice": 24, "allowance": 1000} | fields


def shown(reference, *args, **fields):
    row = reference(make(*args, **fields))["months"][0]
    return row["incidents"], row["down"], row["excused"]


@REFERENCES
def test_bad_minutes(reference):
    assert shown(reference, ["a 10:00 10:00"]) == (1, 1, 0)
    assert shown(reference, ["a 10:00 10:04", "a 10:05 10:09"]) == (1, 10, 0)
    assert shown(reference, ["a 10:00 10:09", "a 10:03 10:12", "b 10:12 10:20"], quorum=2) == (1, 1, 0)


@REFERENCES
def test_joining_then_discarding(reference):
    reports = ["a 10:00 10:01", "a 10:05 10:06", "a 10:11 10:12"]  # 3 and 4 minutes between
    assert shown(reference, reports, join_gap=2) == (3, 6, 0)
    assert shown(reference, reports, join_gap=3) == (2, 9, 0)
    assert shown(reference, reports, join_gap=3, min_length=7) == (1, 7, 0)
    assert shown(reference, reports, join_gap=3, min_length=8) == (0, 0, 0)
    assert shown(reference, reports, join_gap=4, min_length=13) == (1, 13, 0)


@REFERENCES
def test_maintenance(reference):
    reports = ["a 10:00 11:00"]
    assert shown(reference, reports, ["10:00 11:00 24"]) == (1, 1, 60)
    assert shown(reference, reports, ["10:00 11:00 23.5"]) == (1, 61, 0)
    assert shown(reference, reports, ["09:30 10:10 24", "10:00 10:30 48"], allowance=45) == (1, 46, 45)
    assert shown(reference, reports, ["09:00 12:00 24"], min_length=61) == (1, 0, 180)


@REFERENCES
def test_months_and_availability(reference):
    data = make(first_month="2024-02", months=2)
    data["reports"] = [{"probe": "a", "start": "2024-02-29 23:59", "end": "2024-03-01 00:01"}]
    out = reference(data)
    assert [(row["incidents"], row["down"], row["availability"]) for row in out["months"]] == [(1, 1, 99997), (0, 2, 99995)]
    assert out["overall"] == 99996
    data["maintenance"] = [{"start": f"2024-02-{d:02} 00:00", "end": f"2024-02-{d + 7:02} 00:00",
                            "announced": "2024-01-01 00:00"} for d in (1, 8, 15, 22)]
    data["maintenance"].append({"start": "2024-02-29 00:00", "end": "2024-03-01 00:00", "announced": "2024-01-01 00:00"})
    out = reference(data | {"allowance": 50000})
    assert out["months"][0]["availability"] is None and out["overall"] == out["months"][1]["availability"] == 99995


GOOD_DATA = make(["a 10:00 10:09"])
ROW = {"month": "2025-03", "incidents": 1, "excused": 0, "down": 10, "availability": 99977}
GOOD = {"months": [ROW], "overall": 99977}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, [], 3, "abc", {}, NESTED, [ROW], GOOD | {"overall": None}, GOOD | {"overall": 99977.0}, GOOD | {"extra": 1},
           GOOD | {"months": []}, GOOD | {"months": [ROW, ROW]}, GOOD | {"months": None}, GOOD | {"overall": 10**5000}]
    bad += [GOOD | {"months": [ROW | change]} for change in (
        {"month": "2025-3"}, {"incidents": True}, {"excused": False}, {"down": 10.0}, {"down": "10"}, {"availability": None},
        {"more": 1}, {"down": 10**5000}, {"down": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def time(text):
        value = datetime.strptime(text, "%Y-%m-%d %H:%M")
        assert value.strftime("%Y-%m-%d %H:%M") == text and 2000 <= value.year <= 2099
        return value

    assert set(data) == {"first_month", "months", "reports", "quorum", "join_gap", "min_length", "maintenance", "notice",
                         "allowance"}
    limits = {"months": (1, 12), "quorum": (1, 10), "join_gap": (0, 1440), "min_length": (0, 1440), "notice": (0, 720),
              "allowance": (0, 50000)}
    for key, (low, high) in limits.items():
        assert type(data[key]) is int and low <= data[key] <= high
    begin = datetime.strptime(data["first_month"], "%Y-%m")
    assert begin.strftime("%Y-%m") == data["first_month"] and begin.year >= 2000
    assert begin.year * 12 + begin.month - 1 + data["months"] <= 2100 * 12
    assert len(data["reports"]) <= 60 and len(data["maintenance"]) <= 30
    for report in data["reports"]:
        assert set(report) == {"probe", "start", "end"}
        assert report["probe"].isalpha() and report["probe"].islower() and len(report["probe"]) <= 12
        assert timedelta(0) <= time(report["end"]) - time(report["start"]) <= timedelta(days=7)
    for window in data["maintenance"]:
        assert set(window) == {"start", "end", "announced"}
        assert timedelta(0) < time(window["end"]) - time(window["start"]) <= timedelta(days=7)
        assert time(window["announced"]) <= time(window["start"])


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
    """Both rules changed at once gives another answer than either change alone, and than none."""
    one, other = (RULES[name] for name in PAIRS[pair])
    versions = [first.reference, without(one), without(other), without([*one, *other])]
    met = 0
    for data in truth.inputs:
        right, a, b, both = (version(data) for version in versions)
        met += both not in (right, a, b)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

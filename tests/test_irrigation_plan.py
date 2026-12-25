import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "irrigation_plan"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "rain day: only above the limit": [('if rain >= data["rain_limit"]', 'if rain > data["rain_limit"]')],
    "delay: off days counted": [
        ('            status = "off"\n        elif delay',
         '            delay = max(0, delay - 1)\n            status = "off"\n        elif delay')],
    "delay: rain on an off day ignored": [('if rain >= data["rain_limit"]:', 'if rain >= data["rain_limit"] and not off:')],
    "delay: the rain day is the first of its days": [('delay = data["rain_delay"]', 'delay = max(0, data["rain_delay"] - 1)')],
    "delay: added to what is left": [('delay = data["rain_delay"]', 'delay = max(0, delay - 1) + data["rain_delay"]')],
    "delay: rain during a delay ignored": [
        ('delay = data["rain_delay"]', 'delay = data["rain_delay"] if delay == 0 else delay - (not off)')],
    "next due: counted from the due day": [('day, day + zones[i]["interval"]', 'day, due[i] + zones[i]["interval"]')],
    "not watered: due again an interval later": [
        ("        for i in skipped + placed:",
         '        for i in range(len(zones)):\n            if due[i] == day and i not in skipped + placed:\n'
         '                due[i] += zones[i]["interval"]\n        for i in skipped + placed:')],
    "percent: rounded down": [('data["percent"] + 99) // 100', 'data["percent"]) // 100')],
    "percent: applied after the rain": [
        ('minutes = (zone["minutes"] * data["percent"] + 99) // 100', 'minutes = zone["minutes"]'),
        ('            if minutes < data["min_run"]', '            minutes = (minutes * data["percent"] + 99) // 100\n'
         '            if minutes < data["min_run"]')],
    "rain: covered zones too": [('if not zone["covered"]', "if True")],
    "rain: not the current day": [('data["rain"][watered[i]:day]', 'data["rain"][watered[i]:day - 1]')],
    "rain: the day of the last watering too": [('data["rain"][watered[i]:day]', 'data["rain"][max(0, watered[i] - 1):day]')],
    "rain: only the current day": [('data["rain"][watered[i]:day]', 'data["rain"][day - 1:day]')],
    "min_run: exactly that long is too short": [('if minutes < data["min_run"]', 'if minutes <= data["min_run"]')],
    "min_run: only runs of nothing are skipped": [('if minutes < data["min_run"]', "if minutes <= 0")],
    "skipped: stays due": [("for i in skipped + placed:", "for i in placed:")],
    "skipped: rain still counts later": [
        ("            watered[i], due[i] = day,", "            watered[i], due[i] = watered[i] if i in skipped else day,")],
    "order: not by due day": [("queue.append((due[i], ", "queue.append(("), ("for _, negative, i in", "for negative, i in")],
    "order: shorter first": [("(due[i], -minutes, i)", "(due[i], minutes, i)"), ("start - negative", "start + negative")],
    "order: length not compared": [
        ("(due[i], -minutes, i)", "(due[i], i, -minutes)"), ("for _, negative, i in", "for _, i, negative in")],
    "order: equal zones by name": [
        ("(due[i], -minutes, i)", '(due[i], -minutes, zone["name"], i)'), ("for _, negative, i in", "for _, negative, _, i in")],
    "start: may be before one already placed": [
        ('start = max([data["open"], *(run[0] for run in runs)])\n    while True:\n',
         'for start in sorted({data["open"], *(run[1] for run in runs)}):\n        run = range(start, start + length)\n'
         '        if all(sum(a <= m < b for a, b, _ in runs) < data["max_zones"] and '
         'sum(f for a, b, f in runs if a <= m < b) + flow <= data["max_flow"] for m in run):\n            return start\n'
         '    while True:\n'),
        ("def _earliest(data, runs, flow):", "def _earliest(data, runs, flow, length):"),
        ('_earliest(data, runs, zones[i]["flow"])', '_earliest(data, runs, zones[i]["flow"], -negative)')],
    "limits: only max_zones": [('sum(run[2] for run in running) + flow <= data["max_flow"]', "True")],
    "limits: only max_flow": [('len(running) < data["max_zones"]', "True")],
    "limits: max_flow must not be reached": [
        ('+ flow <= data["max_flow"]', '+ flow < data["max_flow"] + (not running)')],
    "limits: a zone still runs at its last minute": [("if run[1] > start]", "if run[1] >= start]"),
                                                      ("min(run[1] for run in running)", "min(run[1] for run in running) + 1")],
    "close: a run must end before it": [('if end > data["close"]', 'if end >= data["close"]')],
    "close: only the start counts": [('if end > data["close"]', 'if start >= data["close"]')],
    "put off: ends the day": [('if end > data["close"]', 'if put_off or end > data["close"]')],
}


def _status_days(data, status):
    return [row["day"] for row in first.reference(data) if row["status"] == status]


# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "an off day falls into a delay that goes on after it": lambda data: any(
        day + 1 in _status_days(data, "rain") and data["rain"][day] < data["rain_limit"] for day in _status_days(data, "off")),
    "a zone is put off and a later one still runs": lambda data: first.check(
        data, without(RULES["put off: ends the day"])(data)) is not None,
    "a zone put off is first in line on a later day": lambda data: any(
        a["put_off"] and b["runs"] and b["runs"][0]["zone"] in a["put_off"]
        for a, b in zip(first.reference(data), first.reference(data)[1:])),
    "a skipped zone runs later": lambda data: any(
        name in [run["zone"] for later in first.reference(data)[row["day"]:] for run in later["runs"]]
        for row in first.reference(data) for name in row["skipped"]),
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


def zone(name, minutes=10, **fields):
    return {"name": name, "first_due": 1, "interval": 1, "minutes": minutes, "flow": 1, "covered": False} | fields


def make(rain, *zones, **fields):
    return {"rain": rain, "off_days": [], "rain_limit": 10, "rain_delay": 0, "open": 0, "close": 100, "max_zones": 1,
            "max_flow": 10, "percent": 100, "minutes_per_mm": 1, "min_run": 1, "zones": list(zones)} | fields


def runs(reference, *args, **fields):
    """One text per day: every run as name, start and end."""
    return [" ".join(f"{run['zone']}{run['start']}-{run['end']}" for run in row["runs"])
            for row in reference(make(*args, **fields))]


@REFERENCES
def test_days_without_watering(reference):
    def statuses(rain, **fields):
        return "".join(row["status"][1] for row in reference(make(rain, zone("a"), **fields)))  # p, f or a

    assert statuses([10, 9, 0]) == "app"
    assert statuses([10, 0, 0, 0], rain_delay=2) == "aaap"
    assert statuses([10, 0, 0, 0, 0], rain_delay=2, off_days=[2]) == "afaap"
    assert statuses([10, 0, 0, 0], rain_delay=1, off_days=[1]) == "fapp"
    assert statuses([10, 0, 10, 0, 0, 0], rain_delay=2) == "aaaaap"


@REFERENCES
def test_due_days(reference):
    assert runs(reference, [0] * 6, zone("a", interval=2), off_days=[3]) == ["a0-10", "", "", "a0-10", "", "a0-10"]
    assert runs(reference, [0] * 3, zone("a", first_due=2, interval=5)) == ["", "a0-10", ""]


@REFERENCES
def test_run_times(reference):
    assert runs(reference, [0], zone("a", 5), percent=50) == ["a0-3"]
    assert runs(reference, [2], zone("a", 5), percent=50) == ["a0-1"]
    assert runs(reference, [1, 4, 2], zone("a", 9, interval=2)) == ["a0-8", "", "a0-3"]
    assert runs(reference, [1, 4, 2], zone("a", 9, first_due=3)) == ["", "", "a0-2"]
    assert runs(reference, [5], zone("a", covered=True)) == ["a0-10"]


@REFERENCES
def test_skipped_zones(reference):
    rows = reference(make([5, 6, 0, 0], zone("a", interval=2), min_run=5))
    assert [(len(row["runs"]), row["skipped"]) for row in rows] == [(1, []), (0, []), (0, ["a"]), (0, [])]
    assert runs(reference, [6, 0, 0], zone("a"), min_run=5) == ["", "a0-10", "a0-10"]


@REFERENCES
def test_order_and_limits(reference):
    assert runs(reference, [0], zone("a"), zone("b", 20), zone("c", 20)) == ["b0-20 c20-40 a40-50"]
    assert runs(reference, [0, 0], zone("a", 50, first_due=2), zone("b"), off_days=[1]) == ["", "b0-10 a10-60"]
    assert runs(reference, [0], zone("a", 30), zone("b", 20), zone("c"), max_zones=2) == ["a0-30 b0-20 c20-30"]
    flows = zone("a", 30, flow=6), zone("b", 20, flow=5), zone("c", 10, flow=4)
    assert runs(reference, [0], *flows, max_zones=3) == ["a0-30 b30-50 c30-40"]


@REFERENCES
def test_zones_that_are_put_off(reference):
    zones = zone("a", 60, interval=3), zone("b", 50, interval=3), zone("c", 40, interval=3)
    rows = reference(make([0, 0], *zones))
    assert runs(reference, [0, 0], *zones) == ["a0-60 c60-100", "b0-50"]
    assert [row["put_off"] for row in rows] == [["b"], []]


GOOD_DATA = make([0], zone("a"), zone("b"), zone("c", 100), close=20, max_zones=2)
GOOD = [{"day": 1, "status": "open", "runs": [{"zone": "a", "start": 0, "end": 10}, {"zone": "b", "start": 0, "end": 10}],
         "skipped": [], "put_off": ["c"]}]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    run, other = GOOD[0]["runs"]
    bad = [None, {}, 3, "abc", [], NESTED, GOOD * 2, [None], GOOD[0]]
    bad += [[GOOD[0] | change] for change in (
        {"day": True}, {"day": 1.0}, {"day": 2}, {"status": "off"}, {"status": None}, {"more": 1}, {"runs": None},
        {"runs": [run]}, {"runs": [other, run]}, {"runs": [run, None]}, {"runs": [run, other | {"start": False}]},
        {"runs": [run, other | {"end": 10.0}]}, {"runs": [run, other | {"more": 1}]}, {"skipped": None}, {"skipped": ["c"]},
        {"put_off": []}, {"put_off": NESTED}, {"day": 10**5000})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def in_limits(values, limits):
        assert all(type(values[key]) is int and low <= values[key] <= high for key, (low, high) in limits.items())

    settings = {"rain_limit": (1, 100), "rain_delay": (0, 10), "open": (0, 1439), "close": (data["open"] + 1, 1440),
                "max_zones": (1, 20), "max_flow": (1, 1000), "percent": (1, 200), "minutes_per_mm": (0, 20), "min_run": (1, 60)}
    assert set(data) == {"rain", "off_days", "zones", *settings}
    in_limits(data, settings)
    assert 1 <= len(data["rain"]) <= 60 and all(type(rain) is int and 0 <= rain <= 100 for rain in data["rain"])
    assert len(set(data["off_days"])) == len(data["off_days"])
    assert all(type(day) is int and 1 <= day <= len(data["rain"]) for day in data["off_days"])
    assert 1 <= len(data["zones"]) <= 20 and len({one["name"] for one in data["zones"]}) == len(data["zones"])
    for one in data["zones"]:
        limits = {"first_due": (1, 60), "interval": (1, 60), "minutes": (1, 600), "flow": (1, data["max_flow"])}
        assert set(one) == {"name", "covered", *limits} and type(one["covered"]) is bool
        assert 1 <= len(one["name"]) <= 12 and set(one["name"]) <= set("abcdefghijklmnopqrstuvwxyz")
        in_limits(one, limits)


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

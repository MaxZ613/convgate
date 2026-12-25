import copy
import json
import random
from datetime import date

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "bus_timetable"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

LATE = 'delay = updates.get((trip["id"], str(day)), 0)'
KEEP = "        if expected is not None:\n            shown[line]"
KEY = "key=lambda departure: departure[:4]"

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "service day: yesterday's trips after midnight forgotten": [("in (-1, 0, 1)", "in (0, 1)")],
    "service day: tomorrow's trips forgotten": [("in (-1, 0, 1)", "in (-1, 0)")],
    "service day: `day` is the date on the clock": [
        ('"day": day,', '"day": str(date.fromisoformat(data["now"][:10]) + timedelta(planned // DAY)),')],
    "updates: matched to the date on the clock": [
        ("                planned = offset * DAY + time\n",
         "                planned = offset * DAY + time\n"
         '                delay = updates.get((trip["id"], str(today + timedelta(planned // DAY))), 0)\n'
         "                late = max(0, delay or 0)\n")],
    "period: last day out": [('text <= c["to"]', 'text < c["to"]')],
    "period: first day out": [('c["from"] <= text', 'c["from"] < text')],
    "holiday: an ordinary weekday": [('"sun" if text in data["holidays"] else ', "")],
    "holiday: nothing runs": [('"sun" if text in data["holidays"]', '"none" if text in data["holidays"]')],
    "exception: only within the period": [
        ('if exception["day"] == text:',
         'if exception["day"] == text and any(c["id"] == exception["calendar"] and c["from"] <= text <= c["to"]'
         ' for c in data["calendars"]):')],
    "exception: a holiday goes first": [
        ('if exception["day"] == text:', 'if exception["day"] == text and text not in data["holidays"]:')],
    "last: out": [('_minutes(trip["last"]) + 1', '_minutes(trip["last"])')],
    "last: always a departure": [
        ('range(_minutes(trip["first"]), _minutes(trip["last"]) + 1, trip["every"])',
         'sorted({*range(_minutes(trip["first"]), _minutes(trip["last"]), trip["every"]), _minutes(trip["last"])})')],
    "early: expected before its planned time": [("late = max(0, delay or 0)", "late = delay or 0")],
    "board: a departure at now is on it": [("if now < planned", "if now <= planned")],
    "board: one at the end is not": [("late <= end", "late < end")],
    "board: chosen by planned time": [("if now < planned + late <= end", "if now < planned <= end")],
    "order: by expected time": [
        (KEY, "key=lambda departure: (departure[0] if departure[4] is None else departure[4], *departure[1:4])")],
    "order: trip before line": [(KEY, "key=lambda departure: (departure[0], departure[2], departure[1], departure[3])")],
    "per line: cancelled ones use it up": [(KEEP, KEEP.replace("expected is not None", "True"))],
    "per line: counted for the whole board": [
        ('shown[line] > data["per_line"]', 'sum(shown.values()) > data["per_line"]')],
    "cancelled: left out": [("if now < planned + late <= end", "if delay is not None and now < planned + late <= end")],
}


# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "a departure of yesterday's service day after midnight has an update": lambda data: any(
        row["day"] < data["now"][:10] and any((u["trip"], u["day"]) == (row["trip"], row["day"]) for u in data["updates"])
        for row in first.reference(data)),
    "a late departure is listed before one expected sooner": lambda data: any(
        a["planned"] < b["planned"] == b["expected"] < a["expected"]
        for a, b in zip(first.reference(data), first.reference(data)[1:]) if a["expected"] and b["expected"]),
    "a holiday and an exception on the same day": lambda data: any(e["day"] in data["holidays"] for e in data["exceptions"]),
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


def make(trips, now="2024-05-08 10:00", weekdays="mon tue wed thu fri", updates=(), exceptions=(), **fields):
    """Trips are (id, line, first, last, every), all on one calendar. 2024-05-08 is a Wednesday."""
    return {
        "calendars": [{"id": "c", "weekdays": weekdays.split(), "from": "2024-05-06", "to": "2024-05-10"}],
        "exceptions": [{"calendar": "c", "day": day, "runs": runs} for day, runs in exceptions],
        "holidays": [],
        "trips": [dict(zip(("id", "line", "first", "last", "every"), trip)) | {"calendar": "c"} for trip in trips],
        "updates": [{"trip": trip, "day": day, "delay": delay} for trip, day, delay in updates],
        "now": now, "within": 60, "per_line": 9,
    } | fields


def board(reference, *args, **fields):
    return " ".join(f"{row['trip']}{row['planned']}" for row in reference(make(*args, **fields)))


@REFERENCES
def test_the_board_starts_after_now_and_includes_its_end(reference):
    trips = [("a", 1, "10:00", "11:05", 5)]
    assert board(reference, trips, within=10) == "a10:05 a10:10"
    assert board(reference, trips, within=65, per_line=20).endswith("a11:00 a11:05")
    assert board(reference, [("a", 1, "10:20", "10:49", 10)]) == "a10:20 a10:30 a10:40"


@REFERENCES
def test_service_days_go_on_past_midnight(reference):
    trips = [("a", 1, "24:10", "24:10", 60)]
    assert board(reference, trips, now="2024-05-06 00:00") == ""  # Monday, and Sunday had no service
    assert board(reference, trips, now="2024-05-11 00:00") == "a00:10"  # Friday night, after the period
    data = make(trips, now="2024-05-11 00:00", updates=[("a", "2024-05-10", 5), ("a", "2024-05-11", None)])
    assert reference(data) == [{"line": 1, "trip": "a", "day": "2024-05-10", "planned": "00:10", "expected": "00:15"}]


@REFERENCES
def test_calendars(reference):
    trips = [("a", 1, "10:30", "10:30", 60)]
    assert board(reference, trips) == "a10:30"
    assert board(reference, trips, holidays=["2024-05-08"]) == ""
    assert board(reference, trips, weekdays="sun", holidays=["2024-05-08"]) == "a10:30"
    assert board(reference, trips, holidays=["2024-05-08"], exceptions=[("2024-05-08", True)]) == "a10:30"
    assert board(reference, trips, exceptions=[("2024-05-08", False)]) == ""
    assert board(reference, trips, now="2024-06-01 10:00", exceptions=[("2024-06-01", True)]) == "a10:30"


@REFERENCES
def test_updates_order_and_the_limit_per_line(reference):
    trips = [("b", 2, "09:50", "09:50", 60), ("a", 2, "10:10", "10:30", 10), ("z", 1, "10:10", "10:10", 60)]
    day = "2024-05-08"
    assert board(reference, trips) == "z10:10 a10:10 a10:20 a10:30"
    assert board(reference, trips, updates=[("b", day, 45)], per_line=2) == "b09:50 z10:10 a10:10"
    assert board(reference, trips, updates=[("a", day, None), ("z", day, -20)], per_line=1) == "z10:10 a10:10 a10:20 a10:30"
    assert board(reference, trips, updates=[("b", day, None)]) == "z10:10 a10:10 a10:20 a10:30"


GOOD_DATA = make([("a", 1, "10:30", "10:40", 10)])
GOOD = [{"line": 1, "trip": "a", "day": "2024-05-08", "planned": time, "expected": time} for time in ("10:30", "10:40")]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, {}, 3, "abc", [], NESTED, GOOD[:1], GOOD[::-1], GOOD * 2, [None, GOOD[1]]]
    bad += [[GOOD[0] | change, GOOD[1]] for change in (
        {"line": 1.0}, {"line": True}, {"line": "1"}, {"line": 10**5000}, {"expected": None}, {"planned": NESTED},
        {"day": "2024-05-09"}, {"more": 1})]
    for output in bad:
        assert check(GOOD_DATA, output)


def _is_time(text, hours):
    return len(text) == 5 and text[2] == ":" and 0 <= int(text[:2]) < hours and 0 <= int(text[3:]) < 60


def _is_day(text, low=2000, high=2099):
    return str(date.fromisoformat(text)) == text and low <= int(text[:4]) <= high


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"calendars", "exceptions", "holidays", "trips", "updates", "now", "within", "per_line"}
    for key, limit in (("calendars", 20), ("exceptions", 100), ("holidays", 50), ("trips", 50), ("updates", 100)):
        assert len(data[key]) <= limit
    names = {}
    for key in ("calendars", "trips"):
        names[key] = [row["id"] for row in data[key]]
        assert len(set(names[key])) == len(names[key])
        assert all(1 <= len(n) <= 8 and n.isascii() and n.isalpha() and n.islower() for n in names[key])
    for c in data["calendars"]:
        assert set(c) == {"id", "weekdays", "from", "to"} and len(set(c["weekdays"])) == len(c["weekdays"])
        assert set(c["weekdays"]) <= set(first.WEEKDAYS) and _is_day(c["from"]) and _is_day(c["to"]) and c["from"] <= c["to"]
    for e in data["exceptions"]:
        assert set(e) == {"calendar", "day", "runs"} and type(e["runs"]) is bool
        assert e["calendar"] in names["calendars"] and _is_day(e["day"])
    assert len({(e["calendar"], e["day"]) for e in data["exceptions"]}) == len(data["exceptions"])
    assert len(set(data["holidays"])) == len(data["holidays"]) and all(map(_is_day, data["holidays"]))
    for t in data["trips"]:
        assert set(t) == {"id", "line", "calendar", "first", "last", "every"} and t["calendar"] in names["calendars"]
        assert _is_time(t["first"], 30) and _is_time(t["last"], 30) and t["first"] <= t["last"]
        assert type(t["line"]) is type(t["every"]) is int and 1 <= t["line"] <= 999 and 5 <= t["every"] <= 1440
    for u in data["updates"]:
        assert set(u) == {"trip", "day", "delay"} and u["trip"] in names["trips"] and _is_day(u["day"])
        assert u["delay"] is None or type(u["delay"]) is int and -60 <= u["delay"] <= 600
    assert len({(u["trip"], u["day"]) for u in data["updates"]}) == len(data["updates"])
    assert _is_day(data["now"][:10], 2001, 2098) and data["now"][10] == " " and _is_time(data["now"][11:], 24)
    assert type(data["within"]) is type(data["per_line"]) is int
    assert 1 <= data["within"] <= 1440 and 1 <= data["per_line"] <= 20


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
    met = sum(bool(PAIRS[pair](data)) for data in truth.inputs)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

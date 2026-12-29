import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import MORE, SEED, Truth

FOLDER = TASKS / "room_bookings"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "weekly: weeks counted from first, not from its Monday": [
        ("(day - monday).days // 7 %", "(day - first).days // 7 %")],
    "weekly: every ignored": [('(day - monday).days // 7 % series["every"] == 0', "True")],
    "monthly: last day of a month without that day": [
        ("hit = day.day == first.day and", "hit = day.day == min(first.day, monthrange(day.year, day.month)[1]) and"),
        ("from datetime import", "from calendar import monthrange\nfrom datetime import")],
    "monthly: every ignored": [('months % series["every"] == 0', "True")],
    "stop: is a date of the series too": [("day < stop:", "day <= stop:")],
    "stop: also ends moved bookings": [
        ('if not data["from"] <= day', 'if series["stop"] and day >= series["stop"]:\n                continue\n'
         '            if not data["from"] <= day')],
    "times: ignored": [('if series["times"] is None else found[: series["times"]]', "")],
    "times: skipped dates not counted": [
        ("        if hit:", '        if hit and day.isoformat() not in series["skip"]:')],
    "times: counted from the start of the period": [
        ("in _dates(series, last):", 'in _dates(series | {"times": None}, last, data["from"], series["times"]):'),
        ("def _dates(series, last):", 'def _dates(series, last, begin="", most=None):'),
        ('return found if series["times"] is None else found[: series["times"]]',
         "return [day for day in found if day < begin] + [day for day in found if day >= begin][:most]")],
    "skip and move: the move wins": [
        ('if original in series["skip"]:', 'if original in series["skip"] and original not in moves:')],
    "moves: ignored": [("move = moves.get(original)", "move = None")],
    "moves: of days that are no dates count too": [
        ("for original in _dates(series, last):", "for original in sorted({*_dates(series, last), *moves}):")],
    "closed: checked before the move": [('day in data["closed"]', 'original in data["closed"]')],
    "closed: ignored": [('or day in data["closed"]', "")],
    "period: checked before the move": [('data["from"] <= day <= data["to"]', 'data["from"] <= original <= data["to"]')],
    "period: to is not in it": [('<= day <= data["to"]', '<= day < data["to"]')],
    "gap: ignored": [('timedelta(minutes=room["gap"])', "timedelta(0)")],
    "gap: exactly the gap is too little": [
        ('booking["begin"] < other["end"] + gaps[room] and other["begin"] < booking["end"] + gaps[room]',
         'booking["begin"] <= other["end"] + gaps[room] and other["begin"] <= booking["end"] + gaps[room]')],
    "clash: only between bookings of one day": [
        ('for other in granted[room]\n', 'for other in granted[room] if other["row"]["date"] == booking["row"]["date"]\n')],
    "priority: lowest number first": [('(-series["priority"],', '(series["priority"],')],
    "priority: ignored, earliest start first": [
        ('sorted(found, key=lambda booking: booking["key"])', 'sorted(found, key=lambda booking: booking["begin"])')],
    "equal priority: moved ones not behind": [("move is not None, place", "place")],
    "equal priority: earliest start before place in the list": [("place, original)", "day, start, place, original)")],
    "equal priority: by id, not by place in the list": [("move is not None, place,", 'move is not None, series["id"],')],
    "one series: by the day after the move": [("place, original)", "place, day, start)")],
    "refused bookings block too": [("        if not blockers:\n", "        if True:\n")],
    "blocked_by: the one granted first": [('min(blockers, key=lambda other: other["begin"])', "blockers[0]")],
    "dates: worked out only up to the end of the period": [("last = date.fromisoformat(max(everything))", 'last = date.fromisoformat(data["to"])')],
    "dates: worked out only up to 65 days after the period": [
        ("last = date.fromisoformat(max(everything))", 'last = min(date.fromisoformat(max(everything)), date.fromisoformat(data["to"]) + timedelta(days=65))')],
    "dates: before the period left out, also when moved in": [
        ("            move = moves.get(original)\n", '            move = moves.get(original) if original >= data["from"] else None\n')],
    "output: equal entries by id": [('row["start"], row["room"])', 'row["start"], row["room"], row["series"])')],
    "output: room not compared": [('row["start"], row["room"])', 'row["start"])')],
}


def _moves_that_count(data):
    """(series, move) for moves of real, unskipped dates."""
    for series in data["series"]:
        if not series["moves"]:
            continue
        dates = first._dates(series, first.date.fromisoformat(max(move["date"] for move in series["moves"])))
        for move in series["moves"]:
            if move["date"] in dates and move["date"] not in series["skip"]:
                yield series, move


def _takes_place(data, day):
    return data["from"] <= day <= data["to"] and day not in data["closed"]


# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "a move saves a booking from a closed day": lambda data: any(
        move["date"] in data["closed"] and data["from"] <= move["date"] <= data["to"] and _takes_place(data, move["to_date"])
        for _, move in _moves_that_count(data)),
    "a move brings a booking into the period": lambda data: any(
        not data["from"] <= move["date"] <= data["to"] and _takes_place(data, move["to_date"])
        for _, move in _moves_that_count(data)),
    "a moved booking is held on stop or later": lambda data: any(
        series["stop"] and move["to_date"] >= series["stop"] and _takes_place(data, move["to_date"])
        for series, move in _moves_that_count(data)),
    "a booking clashes with one of its own series": lambda data: any(
        row["blocked_by"] == row["series"] for row in first.reference(data)),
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


def series(name="a", **fields):
    return {"id": name, "room": "oak", "priority": 1, "first": "2024-01-01", "repeat": "weekly", "every": 1, "weekdays": [1],
            "times": None, "stop": None, "start": "10:00", "minutes": 60, "skip": [], "moves": []} | fields


def make(*all_series, gap=0, **fields):
    """January 2024 began on a Monday."""
    return {"from": "2024-01-01", "to": "2024-01-31", "closed": [], "rooms": [{"name": "oak", "gap": gap}],
            "series": list(all_series)} | fields


def move(day, to_date, to_start="10:00"):
    return {"date": day, "to_date": to_date, "to_start": to_start}


def days(reference, *all_series, **fields):
    return [int(row["date"][8:]) for row in reference(make(*all_series, **fields))]


def verdicts(reference, *all_series, **fields):
    """{series: what blocked it} for inputs with one booking per series."""
    return {row["series"]: row["blocked_by"] for row in reference(make(*all_series, to="2024-01-01", **fields))}


@REFERENCES
def test_dates_of_a_series(reference):
    assert days(reference, series()) == [1, 8, 15, 22, 29]
    assert days(reference, series(first="2024-01-04", every=2, weekdays=[5, 2])) == [5, 16, 19, 30]
    assert days(reference, series(stop="2024-01-15")) == [1, 8]
    assert days(reference, series(times=2, stop="2024-01-29")) == [1, 8]
    assert days(reference, series(first="2023-12-25", times=2)) == [1]
    monthly = series(first="2023-10-31", repeat="monthly", weekdays=[], times=3)
    assert days(reference, monthly) == [31]
    assert days(reference, monthly | {"times": 2}) == []
    assert days(reference, monthly | {"every": 2}, to="2024-03-01") == []


@REFERENCES
def test_skipped_and_moved_dates(reference):
    assert days(reference, series(times=3, skip=["2024-01-08"])) == [1, 15]
    assert days(reference, series(times=2, moves=[move("2024-01-08", "2024-01-20")])) == [1, 20]
    assert days(reference, series(stop="2024-01-09", moves=[move("2024-01-08", "2024-01-20")])) == [1, 20]
    assert days(reference, series(times=2, skip=["2024-01-08"], moves=[move("2024-01-08", "2024-01-20")])) == [1]
    assert days(reference, series(times=1, moves=[move("2024-01-09", "2024-01-20")])) == [1]


@REFERENCES
def test_closed_days_and_the_period(reference):
    moves = [move("2024-01-08", "2024-01-09"), move("2024-01-15", "2024-01-16"), move("2024-02-05", "2024-01-31")]
    assert days(reference, series(moves=moves), closed=["2024-01-08", "2024-01-16"]) == [1, 9, 22, 29, 31]


@REFERENCES
def test_gaps_and_blockers(reference):
    early, late = series("a"), series("b", start="11:15")
    assert verdicts(reference, early, late, gap=15) == {"a": None, "b": None}
    assert verdicts(reference, early, late, gap=16) == {"a": None, "b": "a"}
    assert verdicts(reference, late, early, gap=16) == {"a": "b", "b": None}
    long = series("c", start="09:30", minutes=300)
    assert verdicts(reference, late, early, long) == {"a": None, "b": None, "c": "a"}
    assert verdicts(reference, early, series("d", start="10:30"), late) == {"a": None, "d": "a", "b": None}
    night = series("n", start="23:30", minutes=120), series("m", weekdays=[2], start="01:00")
    assert [row["blocked_by"] for row in reference(make(*night, to="2024-01-02"))] == [None, "n"]


@REFERENCES
def test_the_order_of_claims(reference):
    assert verdicts(reference, series("a"), series("b", priority=2)) == {"a": "b", "b": None}
    assert verdicts(reference, series("b", start="10:30"), series("a")) == {"a": "b", "b": None}
    same = [move("2024-01-01", "2024-01-01")]
    assert verdicts(reference, series("a", moves=same), series("b")) == {"a": "b", "b": None}
    assert verdicts(reference, series("a", moves=same, priority=2), series("b")) == {"a": None, "b": "a"}
    swapped = series(weekdays=[1, 2], moves=[move("2024-01-01", "2024-01-03", "10:30"), move("2024-01-02", "2024-01-03")])
    rows = reference(make(swapped, to="2024-01-03"))
    assert [(row["start"], row["blocked_by"]) for row in rows] == [("10:00", "a"), ("10:30", None)]


GOOD_DATA = make(series("a"), series("b"), to="2024-01-01")
GOOD = [{"date": "2024-01-01", "start": "10:00", "room": "oak", "series": "a", "granted": True, "blocked_by": None},
        {"date": "2024-01-01", "start": "10:00", "room": "oak", "series": "b", "granted": False, "blocked_by": "a"}]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, {}, 3, "abc", [], NESTED, GOOD[:1], GOOD[::-1], [*GOOD, GOOD[0]], [None, GOOD[1]]]
    bad += [[GOOD[0] | change, GOOD[1]] for change in (
        {"granted": 1}, {"granted": False}, {"blocked_by": ""}, {"blocked_by": "b"}, {"start": "10:0"}, {"date": 20240101},
        {"more": 1}, {"series": 10**5000}, {"room": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def is_word(text):
        return type(text) is str and 1 <= len(text) <= 12 and set(text) <= set("abcdefghijklmnopqrstuvwxyz")

    def is_int(value, low, high):
        return type(value) is int and low <= value <= high

    dates, times = [data["from"], data["to"], *data["closed"]], []
    assert set(data) == {"from", "to", "closed", "rooms", "series"}
    assert len(data["rooms"]) <= 10 and len(data["series"]) <= 20 and len(data["closed"]) <= 50
    assert all(set(room) == {"name", "gap"} and is_word(room["name"]) and is_int(room["gap"], 0, 120) for room in data["rooms"])
    names, ids = [room["name"] for room in data["rooms"]], [one["id"] for one in data["series"]]
    assert len(set(names)) == len(names) and len(set(ids)) == len(ids) and all(map(is_word, ids))
    for one in data["series"]:
        assert set(one) == set(series())
        assert one["room"] in names and is_int(one["priority"], 1, 9) and is_int(one["every"], 1, 12)
        assert one["repeat"] in ("weekly", "monthly") and (one["repeat"] == "weekly") == bool(one["weekdays"])
        assert all(is_int(day, 1, 7) for day in one["weekdays"]) and is_int(one["minutes"], 1, 1440)
        assert one["times"] is None or is_int(one["times"], 1, 200)
        assert all(set(entry) == {"date", "to_date", "to_start"} for entry in one["moves"])
        moved = [entry["date"] for entry in one["moves"]]
        for some in (one["weekdays"], one["skip"], moved):
            assert len(set(some)) == len(some) <= 20
        dates += [one["first"], *one["skip"], *moved, *(entry["to_date"] for entry in one["moves"])]
        dates += [one["stop"]] if one["stop"] is not None else []
        times += [one["start"], *(entry["to_start"] for entry in one["moves"])]
    assert len(set(data["closed"])) == len(data["closed"])
    parsed = [first.date.fromisoformat(day) for day in dates]
    assert [day.isoformat() for day in parsed] == dates and min(dates) >= "2000-01-01" and max(dates) <= "2099-12-31"
    assert (max(parsed) - min(parsed)).days <= 1000 and 0 <= (parsed[1] - parsed[0]).days <= 61
    assert all(len(time) == 5 and "00:00" <= time <= "23:59" and time[2] == ":" and time[3:] <= "59" for time in times)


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


def test_the_added_inputs_come_last_and_change_none_of_the_first():
    source, rng = load_module(FOLDER / "truth" / "inputs.py"), random.Random(SEED)
    first_ones = [source.generate(rng) for _ in range(300)]
    inputs = Truth(Task(FOLDER), n=300).inputs
    assert inputs[:300] == first_ones and len(inputs) == 300 + MORE
    assert inputs[300:] == Truth(Task(FOLDER), n=5).inputs[5:]


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

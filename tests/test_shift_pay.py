import copy
import random
import re
from datetime import date, datetime, timedelta

import pytest

from convgate.__main__ import main
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "shift_pay"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# Each rule turned off, or replaced by its habitual version, as edits to check.py: {rule: [(old, new), ...]}.
RULES = {
    "site offset ignored": [('* (-1 if site["utc_offset"][0] == "-" else 1)', "* 0")],
    "whole shift in the week it starts": [
        ("while start < end:", "week_day = start.date()\n        while start < end:"),
        ("sunday = day - timedelta(days=day.isoweekday() % 7)",
         "sunday = week_day - timedelta(days=week_day.isoweekday() % 7)")],
    "holiday decided by the day the shift starts": [
        ("while start < end:", "first_day = start.date()\n        while start < end:"),
        ("holiday = day in holidays", "holiday = first_day in holidays")],
    "weeks start on Monday": [("day.isoweekday() % 7", "day.weekday()")],
    "break also at exactly the limit": [('> timedelta(minutes=rules["break_after"])', '>= timedelta(minutes=rules["break_after"])')],
    "break at the start of the shift": [('end -= timedelta(minutes=rules["break_minutes"])',
                                         'start += timedelta(minutes=rules["break_minutes"])')],
    "break right after the limit": [
        ('end -= timedelta(minutes=rules["break_minutes"])',
         'begin = start + timedelta(minutes=rules["break_after"])\n'
         '            pause = begin, min(end, begin + timedelta(minutes=rules["break_minutes"]))\n'
         '        else:\n            pause = end, end'),
        ("while start < end:", "while start < end:\n            if pause[0] <= start < pause[1]:\n"
                               "                start = pause[1]\n                continue"),
        ("stop = min([end]", "stop = min([end] + [pause[0]] * (pause[0] > start)")],
    "night includes the minute at 06:00": [
        ("(6, 22, 24)", "(6, 6 + 1 / 60, 22, 24)"),
        ("start.hour < 6", "start.hour * 60 + start.minute <= 360")],
    "night excludes the minute at 22:00": [
        ("(6, 22, 24)", "(6, 22, 22 + 1 / 60, 24)"),
        ("start.hour >= 22", "start.hour * 60 + start.minute > 1320")],
    "overtime in the order of the input": [('sorted(data["shifts"], key=lambda shift: shift["start"])', 'data["shifts"]')],
    "holiday minutes use up the limit": [("week[3] += 0 if holiday else length", "week[3] += length")],
    "holiday minutes can be overtime": [
        ("overtime = not holiday and left <= 0", "overtime = left <= 0"),
        ("if not holiday and not overtime:", "if not overtime:"),
        ("week[3] += 0 if holiday else length", "week[3] += length")],
    "extras add up": [("percent = max(percents)", "percent = sum(percents)")],
    "half a cent to even": [("floor(pay + Fraction(1, 2))", "round(pay)")],
    "half a cent down": [("floor(pay + Fraction(1, 2))", "-floor(Fraction(1, 2) - pay)")],
    "rounded per piece": [("Fraction(length * rates[shift[\"employee\"]] * (100 + percent), 6000)",
                           "floor(Fraction(length * rates[shift[\"employee\"]] * (100 + percent), 6000) + Fraction(1, 2))")],
    "ordered by employee first": [("in sorted(weeks.items())", "in sorted(weeks.items(), key=lambda item: item[0][::-1])")],
    "weeks with only a break are listed": [
        ("if end - start >", "weeks.setdefault(((end - timedelta(minutes=1)).date() - timedelta(days=(end - timedelta("
                             "minutes=1)).isoweekday() % 7), shift['employee']), [0, 0, Fraction(0), 0])\n"
                             "        if end - start >")],
}


def changed(edits, tmp_path):
    """The reference with these edits, in a copy."""
    source = (FOLDER / "check.py").read_text(encoding="utf-8")
    for old, new in edits:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    path = tmp_path / "changed.py"
    path.write_text(source, encoding="utf-8")
    return load_module(path).reference


def make(shifts, holidays=(), offset="+00:00", rate=600, **rules):
    return {
        "site": {"utc_offset": offset, "holidays": list(holidays)},
        "rules": {"break_after": 1440, "break_minutes": 30, "weekly_limit": 10080, "night_percent": 0,
                  "overtime_percent": 0, "holiday_percent": 0, **rules},
        "employees": [{"id": "a", "rate": rate}, {"id": "b", "rate": rate}],
        "shifts": [{"employee": "a", "start": start + "Z", "end": end + "Z"} for start, end in shifts],
    }


def entry(week, paid, overtime, pay):
    return {"week": week, "employee": "a", "paid_minutes": paid, "overtime_minutes": overtime, "pay": pay}


# At 600 cents an hour, a minute earns 10 cents. 2024-05-05 is a Sunday.

@REFERENCES
def test_offset_and_week(reference):
    shift = [("2024-05-04T23:00", "2024-05-05T01:00")]
    assert reference(make(shift)) == [entry("2024-04-28", 60, 0, 600), entry("2024-05-05", 60, 0, 600)]
    assert reference(make(shift, offset="+01:00")) == [entry("2024-05-05", 120, 0, 1200)]
    assert reference(make(shift, offset="-00:30")) == [entry("2024-04-28", 90, 0, 900), entry("2024-05-05", 30, 0, 300)]
    assert reference(make([("2000-01-01T00:00", "2000-01-01T00:01")])) == [entry("1999-12-26", 1, 0, 10)]


@REFERENCES
def test_the_break(reference):
    def paid(minutes):
        end = datetime(2024, 5, 7, 8) + timedelta(minutes=minutes)
        return [e["paid_minutes"] for e in reference(make([("2024-05-07T08:00", end.isoformat()[:16])], break_after=60))]

    assert paid(60) == [60] and paid(61) == [31]
    # The break is the last half hour, which here is all the work of the new week, and all of the night work.
    shift = [("2024-05-04T18:00", "2024-05-05T00:30")]
    assert reference(make(shift, break_after=360)) == [entry("2024-04-28", 360, 0, 3600)]
    shift = [("2024-05-07T16:00", "2024-05-07T22:30")]
    assert reference(make(shift, break_after=360, night_percent=100)) == [entry("2024-05-05", 360, 0, 3600)]


@REFERENCES
def test_night_edges(reference):
    def pay(start, end):
        return reference(make([(f"2024-05-07T{start}", f"2024-05-07T{end}")], night_percent=100))[0]["pay"]

    assert pay("21:59", "22:00") == 10 and pay("22:00", "22:01") == 20
    assert pay("05:59", "06:00") == 20 and pay("06:00", "06:01") == 10


@REFERENCES
def test_overtime_holidays_and_the_highest_extra(reference):
    shifts = [("2024-05-08T21:00", "2024-05-08T23:00"), ("2024-05-07T10:00", "2024-05-07T11:00")]
    rules = {"weekly_limit": 90, "night_percent": 20, "overtime_percent": 50}
    # Regular time is Tuesday's hour and 21:00 to 21:30. The rest is overtime, the last hour of it at night.
    assert reference(make(shifts, **rules)) == [entry("2024-05-05", 180, 90, 900 + 900 * 1.5)]
    assert reference(make(shifts, **{**rules, "night_percent": 80})) == [entry("2024-05-05", 180, 90, 900 + 450 + 1080)]
    # With a holiday on Tuesday, all of 21:00 to 22:30 is regular, half an hour of it at night.
    assert reference(make(shifts, ["2024-05-07"], **rules)) == [entry("2024-05-05", 180, 30, 600 + 600 + 360 + 450)]


@REFERENCES
def test_rounding_and_order(reference):
    def pay(minutes, rate):
        return reference(make([("2024-05-07T10:00", f"2024-05-07T10:{minutes}")], rate=rate))[0]["pay"]

    assert [pay(30, rate) for rate in (1, 3, 5)] == [1, 2, 3]
    assert pay(29, 1) == 0
    data = make([("2024-05-07T10:00", "2024-05-07T11:00"), ("2024-05-14T10:00", "2024-05-14T11:00")])
    data["shifts"].append({**data["shifts"][0], "employee": "b"})
    assert [(e["week"][-2:], e["employee"]) for e in reference(data)] == [("05", "a"), ("05", "b"), ("12", "a")]


GOOD = entry("2024-05-05", 60, 0, 600)
DATA = make([("2024-05-07T10:00", "2024-05-07T11:00")])


@CHECKS
def test_what_the_checks_accept(check):
    assert check(DATA, [GOOD]) is None
    assert check(DATA, [{**GOOD, "pay": 600.0}]) is None
    assert check(make([]), []) is None
    for bad in (None, {}, "abc", 3, [], [GOOD, GOOD], [None], [[]], [{}], [{**GOOD, "pay": 601}], [{**GOOD, "pay": "600"}],
                [{**GOOD, "overtime_minutes": False}], [{**GOOD, "overtime_minutes": None}], [{**GOOD, "more": 1}],
                [{**GOOD, "week": "2024-05-06"}], [{**GOOD, "employee": ["a"]}], [{**GOOD, "pay": float("nan")}],
                [{name: value for name, value in GOOD.items() if name != "pay"}]):
        assert check(DATA, bad), bad


def test_the_examples_are_right():
    for example in Task(FOLDER).examples:
        assert first.reference(example["input"]) == second.reference(example["input"]) == example["output"]


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"site", "rules", "employees", "shifts"}
    assert set(data["site"]) == {"utc_offset", "holidays"}
    zone, holidays, rules = data["site"]["utc_offset"], data["site"]["holidays"], data["rules"]
    assert re.fullmatch(r"[+-]\d\d:[0-5]\d", zone, re.ASCII)
    assert -720 <= int(zone[0] + "1") * (int(zone[1:3]) * 60 + int(zone[4:])) <= 840
    assert len(set(holidays)) == len(holidays) <= 50
    assert all(2000 <= date.fromisoformat(day).year <= 2099 for day in holidays)
    limits = {"break_after": (60, 1440), "break_minutes": (0, 60), "weekly_limit": (0, 10080),
              "night_percent": (0, 200), "overtime_percent": (0, 200), "holiday_percent": (0, 200)}
    assert set(rules) == set(limits)
    assert all(type(rules[name]) is int and low <= rules[name] <= high for name, (low, high) in limits.items())
    ids = [employee["id"] for employee in data["employees"]]
    assert len(set(ids)) == len(ids) <= 20 and all(re.fullmatch("[a-z0-9]{1,20}", name) for name in ids)
    assert all(set(e) == {"id", "rate"} and type(e["rate"]) is int and 1 <= e["rate"] <= 20000 for e in data["employees"])
    assert len(data["shifts"]) <= 100
    free = {name: datetime.min for name in ids}
    for shift in sorted(data["shifts"], key=lambda shift: shift["start"]):
        assert set(shift) == {"employee", "start", "end"}
        start, end = (datetime.strptime(shift[name], "%Y-%m-%dT%H:%MZ") for name in ("start", "end"))
        assert start.year >= 2000 and end.year <= 2099 and free[shift["employee"]] <= start
        assert timedelta(minutes=1) <= end - start <= timedelta(days=1)
        free[shift["employee"]] = end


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
    return Truth(Task(FOLDER))


@pytest.fixture(scope="module")
def answers(truth):
    return [first.reference(data) for data in truth.inputs]


def test_truth_inputs_are_valid_and_the_references_agree(truth, answers):
    before = copy.deepcopy(truth.inputs)
    for data, answer in zip(truth.inputs, answers, strict=True):
        assert_valid(data)
        assert second.reference(data) == answer
    assert truth.inputs == before


@pytest.mark.parametrize("rule", RULES)
def test_every_rule_decides_enough_truth_inputs(truth, answers, tmp_path, rule):
    reference = changed(RULES[rule], tmp_path)
    decided = sum(reference(data) != answer for data, answer in zip(truth.inputs, answers))
    print(f"\n{rule}: {decided} of {len(answers)}")
    assert decided >= 60


def test_the_table(tmp_path, capsys):
    main(FOLDER, tmp_path, ["correct", "wrong/smoke"])
    rows = [re.split(r"  +", line) for line in capsys.readouterr().out.split("\n\n")[0].splitlines()[1:]]
    correct = [row for row in rows if row[0].startswith("correct/")]
    assert correct and all(row[1:] == ["right", "passes", "passes"] for row in correct)

import copy
import random
import re
from collections import Counter
from datetime import date

import pytest

from convgate.__main__ import main
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "utc_days"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")
boundaries = load_module(FOLDER / "truth" / "boundaries.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# Worked out by hand. 28 February: 1 - 4. 29 February: nothing. 1 March: 10 - 10.
DATA = {
    "events": [
        {"at": "2024-02-28T00:00:00Z", "value": 1}, {"at": "2024-02-29T05:44:59+05:45", "value": -4},
        {"at": "2024-02-27T23:59:59-00:00", "value": 100}, {"at": "2024-02-29T19:00:00-05:00", "value": 10},
        {"at": "2024-03-02T13:59:59+14:00", "value": -10}, {"at": "2024-03-01T12:30:00-11:30", "value": 100},
    ],
    "first_day": "2024-02-28", "last_day": "2024-03-01",
}
GOOD = [["2024-02-28", -3], ["2024-02-29", 0], ["2024-03-01", 0]]
A, B, C = GOOD


@REFERENCES
def test_the_answer_worked_out_by_hand(reference):
    assert reference(DATA) == GOOD


@REFERENCES
@pytest.mark.parametrize("at, day", [
    ("2024-01-01T00:00:00+00:01", "2023-12-31"), ("2023-12-31T23:59:59-00:01", "2024-01-01"),
    ("2024-03-01T05:29:59+05:30", "2024-02-29"), ("2024-03-01T05:30:00+05:30", "2024-03-01"),
    ("2024-02-29T20:29:59-03:30", "2024-02-29"), ("2024-02-29T20:30:00-03:30", "2024-03-01"),
    ("2100-02-28T10:00:00-14:00", "2100-03-01"), ("2100-03-01T00:00:00+14:00", "2100-02-28"),
    ("1900-03-01T00:00:00+01:00", "1900-02-28"), ("2000-03-01T00:00:00+01:00", "2000-02-29"),
])
def test_the_utc_day_of_one_event(reference, at, day):
    assert reference({"events": [{"at": at, "value": 7}], "first_day": day, "last_day": day}) == [[day, 7]]


def test_the_second_reference_names_every_allowed_day_like_the_standard_library():
    start, end = second._day("1900-01-01"), second._day("2100-12-31")
    base = date(1900, 1, 1).toordinal()
    assert end - start == date(2100, 12, 31).toordinal() - base
    for n in range(end - start + 1):
        assert second._name(start + n) == date.fromordinal(base + n).isoformat()


@CHECKS
@pytest.mark.parametrize("bad", [
    None, {}, "abc", [], [A, B], [B, C], [A, C], [*GOOD, ["2024-03-02", 0]], [["2024-02-27", 100], *GOOD],
    [C, B, A], [A, B, B], [A, B, C, C],
    [A, B, None], [A, B, []], [A, B, ["2024-03-01"]], [A, B, ["2024-03-01", 0, 0]], [A, B, {"2024-03-01": 0}],
    [A, B, ["2024-03-01", 0.0]], [A, B, ["2024-03-01", False]], [A, B, ["2024-03-01", None]],
    [A, B, ["2024-03-01", "0"]], [["2024-02-28", -3.0], B, C],
    [A, B, ["2024-3-1", 0]], [A, B, ["2024-03-01T00:00:00", 0]], [A, B, [20240301, 0]], [A, B, [None, 0]],
    [["2024-02-28", 1], B, C], [A, B, ["2024-03-01", 10]], [A, ["2024-02-29", -4], C],
], ids=repr)
def test_illegal_answers_are_rejected(check, bad):
    assert check(DATA, GOOD) is None
    assert check(DATA, bad)


@REFERENCES
def test_identical_events_all_count(reference):
    event = {"at": "2024-02-28T12:00:00Z", "value": 7}
    data = {"events": [event, event], "first_day": "2024-02-28", "last_day": "2024-02-28"}
    assert reference(data) == [["2024-02-28", 14]]


@CHECKS
def test_the_examples_are_right(check):
    for example in Task(FOLDER).examples:
        assert check(example["input"], example["output"]) is None


def assert_valid(data):
    """Every limit in spec.md."""
    assert set(data) == {"events", "first_day", "last_day"}
    days = [date.fromisoformat(data[name]) for name in ("first_day", "last_day")]
    assert [day.isoformat() for day in days] == [data["first_day"], data["last_day"]]
    assert 0 <= (days[1] - days[0]).days < 400
    assert len(data["events"]) <= 100 and sum(abs(event["value"]) for event in data["events"]) < 2**53
    for event in data["events"]:
        assert set(event) == {"at", "value"} and type(event["value"]) is int
        found = re.fullmatch(r"(\d{4}-\d\d-\d\d)T(\d\d):(\d\d):(\d\d)(?:Z|[+-](\d\d):(\d\d))", event["at"], re.ASCII)
        days.append(date.fromisoformat(found[1]))
        hour, minute, second, offset_hours, offset_minutes = (int(part or 0) for part in found.groups()[1:])
        assert hour < 24 and minute < 60 and second < 60
        assert offset_minutes < 60 and offset_hours * 60 + offset_minutes <= 14 * 60
    assert date(1900, 1, 1) <= min(days) and max(days) <= date(2100, 12, 31)


def test_the_random_generator_is_seeded_and_valid():
    generate = load_module(FOLDER / "random_inputs.py").generate

    def make(seed):
        rng = random.Random(seed)
        return [generate(rng) for _ in range(300)]

    assert make(1) == make(1) != make(2)
    for data in make(1):
        assert_valid(data)


def test_truth_inputs_are_valid_and_hit_every_boundary_often_and_the_references_leave_them_alone():
    truth = Truth(Task(FOLDER))  # stops if the references disagree
    assert len(truth.inputs) == 3000
    assert truth.inputs[:50] == Truth(Task(FOLDER), n=50).inputs != Truth(Task(FOLDER), seed=1, n=50).inputs
    before = copy.deepcopy(truth.inputs)
    hits = Counter(case for data in truth.inputs for case in boundaries.cases(data))
    assert set(hits) == {
        "no events", "a day with no events", "a day whose events add up to 0",
        "at midnight UTC", "one second after midnight UTC", "one second before midnight UTC",
        "half-hour offset", "quarter-hour offset", "one instant with different offsets",
        "moved to the day before", "moved to the day after", "moved across a month's end", "moved across a year's end",
        "moved to or from a leap day", "moved into the range", "moved out of the range",
        "over 50 events", "+00:00 or -00:00", "identical events in the range", "a range of 400 days",
        "28 February 1900 or 2100 in the range", "first or last allowed day in the range", "a total beyond 32 bits",
        "on the first day", "on the last day", "on the day before the first", "on the day after the last",
    }
    assert min(hits.values()) >= 100
    for data in truth.inputs:
        assert_valid(data)
        assert first.reference(data) == second.reference(data)
    assert truth.inputs == before


def test_table(tmp_path, capsys):
    main(FOLDER, tmp_path, ["correct", "wrong/smoke"])
    table = capsys.readouterr().out
    rows = {line.split()[0]: line.split()[1:] for line in table.split("\n\n")[0].splitlines()[1:]}
    correct = {name: cells for name, cells in rows.items() if name.startswith("correct/")}
    wrong = {name: cells for name, cells in rows.items() if name.startswith("wrong/smoke/")}
    assert len(correct) == 4 and all(cells == ["right", "passes", "passes"] for cells in correct.values())
    assert len(wrong) == 6
    assert all(cells[0] == "wrong" for cells in wrong.values())

    main(FOLDER, tmp_path, ["correct", "wrong/smoke"])
    assert capsys.readouterr().out == table

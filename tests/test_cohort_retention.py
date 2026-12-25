import copy
import json
import random
import re
from datetime import datetime, timedelta

import pytest

from convgate.__main__ import main
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "cohort_retention"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# Each rule turned off, or replaced by its habitual version, as edits to check.py: {rule: [(old, new), ...]}.
RULES = {
    "offsets of the events ignored": [
        ('datetime.fromisoformat(event["at"])', 'datetime.fromisoformat(event["at"][:19] + "+00:00")')],
    "week in UTC": [("start.astimezone(timezone(offset))", "start.astimezone(timezone.utc)")],
    "week in the offset of the event": [("start.astimezone(timezone(offset))", "start")],
    "weeks start on Monday": [("day.isoweekday() % 7", "day.weekday()")],
    "every type is activity": [('kind in data["activity_types"] and at < end', "at < end")],
    "closing events don't end observation": [("[until] + [at for at, kind in events if kind in data[\"closing_types\"]]", "[until]")],
    "only closing events after the start count": [
        ('if kind in data["closing_types"]]',
         'if kind in data["closing_types"] and at > min([a for a, k in events if k in data["activity_types"]], default=at)]')],
    "observation ends at the latest closing event": [
        ("min([until] + [at for at, kind in events if kind in data[\"closing_types\"]])",
         "min(until, max([at for at, kind in events if kind in data[\"closing_types\"]], default=until))")],
    "events at the end of observation count": [("and at < end)", "and at <= end)")],
    "events after the end of observation count": [("and at < end)", ")")],
    "calendar days": [
        ("append((returns, start, end))", "append((returns, start, end, offset))"),
        ("[(returns, start) for returns, start, end in members", "[(returns, start, offset) for returns, start, end, offset in members"),
        ("for returns, start in observed", "for returns, start, offset in observed"),
        ("any(start + n * DAY <= at < start + (n + 1) * DAY for at in returns)",
         "any((at.astimezone(timezone(offset)).date() - start.astimezone(timezone(offset)).date()).days == n for at in returns)")],
    "a day includes its end": [("<= at < start + (n + 1) * DAY", "<= at <= start + (n + 1) * DAY")],
    "the start counts as a return": [("activity[0], activity[1:]", "activity[0], activity")],
    "events at the time of the start are no returns": [
        ("activity[0], activity[1:]", "activity[0], [at for at in activity if at > activity[0]]")],
    "every user is in the denominator": [(" if start + (n + 1) * DAY <= end]", "]")],
    "observed as soon as the day begins": [("if start + (n + 1) * DAY <= end", "if start + n * DAY <= end")],
    "a day ending with observation isn't observed": [("(n + 1) * DAY <= end", "(n + 1) * DAY < end")],
    "observed on all days or on none": [("if start + (n + 1) * DAY <= end", "if start + (data[\"days\"][-1] + 1) * DAY <= end")],
    "retained without being observed": [
        ("for returns, start in observed", "for returns, start, _ in members")],
    "rates rounded to the nearest": [("len(retained) * 10000 // len(observed)", "round(len(retained) * 10000 / len(observed))")],
    "rate 0 when nobody is observed": [("if observed else None", "if observed else 0")],
    "empty cohorts left out": [
        ("        retention = []\n", "        if not members:\n            sunday += 7 * DAY\n            continue\n        retention = []\n")],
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


def make(events, days=(0, 1), offsets=("+00:00",), until="2024-06-01T00:00:00+00:00"):
    """Events are (user number, type, time); a time without an offset is in UTC."""
    return {
        "observed_until": until, "activity_types": ["open", "buy"], "closing_types": ["close"], "days": list(days),
        "users": [{"id": f"u{n}", "utc_offset": offset} for n, offset in enumerate(offsets)],
        "events": [{"user": f"u{n}", "type": kind, "at": at if len(at) > 19 else at + "+00:00"} for n, kind, at in events],
    }


def counts(report):
    """[(observed, retained), ...] of a report with one cohort."""
    [cohort] = report
    return [(entry["observed"], entry["retained"]) for entry in cohort["retention"]]


@REFERENCES
def test_the_week_is_the_users_own(reference):
    def week(at, offset):
        return reference(make([(0, "open", at)], offsets=[offset]))[0]["week"]

    # 2024-05-05 is a Sunday.
    assert week("2024-05-04T23:59:59", "+00:00") == "2024-04-28" and week("2024-05-05T00:00:00", "+00:00") == "2024-05-05"
    assert week("2024-05-05T04:59:59", "-05:00") == "2024-04-28" and week("2024-05-05T05:00:00", "-05:00") == "2024-05-05"
    assert week("2024-05-05T00:10:00+02:00", "+00:00") == "2024-04-28"
    assert week("2024-05-05T00:10:00+00:00", "-00:30") == "2024-04-28"
    assert week("2024-05-11T23:59:59", "+00:00") == "2024-05-05"


@REFERENCES
def test_days_are_24_hours_and_the_start_is_no_return(reference):
    start = (0, "open", "2024-05-06T20:00:00")

    def retained(*times):
        return [back for _, back in counts(reference(make([start, *((0, "buy", at) for at in times)])))]

    assert retained() == [0, 0]
    assert retained("2024-05-06T20:00:00") == [1, 0]
    assert retained("2024-05-07T19:59:59") == [1, 0]
    assert retained("2024-05-07T20:00:00") == [0, 1]
    assert retained("2024-05-08T19:59:59") == [0, 1]
    assert retained("2024-05-08T20:00:00") == [0, 0]
    assert retained("2024-05-08T01:00:00+05:00") == [0, 1]


@REFERENCES
def test_the_end_of_observation(reference):
    start, back = (0, "open", "2024-05-06T20:00:00"), (0, "open", "2024-05-08T10:00:00")
    assert counts(reference(make([start, back]))) == [(1, 0), (1, 1)]
    assert counts(reference(make([start, back, (0, "close", "2024-05-08T20:00:00")]))) == [(1, 0), (1, 1)]
    assert counts(reference(make([start, back, (0, "close", "2024-05-08T19:59:59")]))) == [(1, 0), (0, 0)]
    assert counts(reference(make([start, back], until="2024-05-08T20:00:00+00:00"))) == [(1, 0), (1, 1)]
    assert counts(reference(make([start, back], until="2024-05-07T19:59:59+00:00"))) == [(0, 0), (0, 0)]
    assert reference(make([start, (0, "close", "2024-05-06T20:00:00")])) == []
    assert reference(make([start, (0, "close", "2024-05-01T00:00:00")])) == []
    assert reference(make([(0, "email", "2024-05-06T20:00:00")])) == reference(make([])) == []


@REFERENCES
def test_rates_and_empty_cohorts(reference):
    events = [(n, "open", "2024-05-06T20:00:00") for n in range(3)] + [(n, "buy", "2024-05-07T21:00:00") for n in (0, 1)]
    events.append((3, "open", "2024-05-23T20:00:00"))
    report = reference(make(events, days=[1, 10], offsets=["+00:00"] * 4))
    assert [(cohort["week"], cohort["users"]) for cohort in report] == [
        ("2024-05-05", 3), ("2024-05-12", 0), ("2024-05-19", 1)]
    assert [[entry["rate"] for entry in cohort["retention"]] for cohort in report] == [[6666, 0], [None, None], [0, None]]


DATA = make([(0, "open", "2024-05-06T20:00:00"), (0, "open", "2024-05-07T21:00:00")], until="2024-05-08T20:00:00+00:00",
            days=[1, 2])
GOOD = [{"week": "2024-05-05", "users": 1, "retention": [
    {"day": 1, "observed": 1, "retained": 1, "rate": 10000}, {"day": 2, "observed": 0, "retained": 0, "rate": None}]}]


def with_change(path, value):
    answer = copy.deepcopy(GOOD)
    place = answer
    for step in path[:-1]:
        place = place[step]
    place[path[-1]] = value
    return answer


@CHECKS
def test_what_the_checks_accept(check):
    assert check(DATA, GOOD) is None
    assert check(DATA, with_change([0, "retention", 0, "rate"], 10000.0)) is None
    assert check(make([]), []) is None
    for bad in (None, {}, "abc", 3, [], GOOD * 2, [None], [[]], [{}]):
        assert check(DATA, bad), bad
    for path, value in [
        ([0, "week"], "2024-05-06"), ([0, "week"], None), ([0, "users"], True), ([0, "users"], "1"), ([0, "users"], 2),
        ([0, "more"], 1), ([0, "retention"], None), ([0, "retention"], []), ([0, "retention"], GOOD[0]["retention"][::-1]),
        ([0, "retention", 0], None), ([0, "retention", 0, "more"], 1), ([0, "retention", 0, "rate"], 9999),
        ([0, "retention", 0, "rate"], float("nan")), ([0, "retention", 1, "rate"], 0), ([0, "retention", 1, "rate"], "null"),
        ([0, "retention", 1, "observed"], False), ([0, "retention", 1, "observed"], []),
    ]:
        assert check(DATA, with_change(path, value)), (path, value)


def test_the_examples_are_right():
    for example in Task(FOLDER).examples:
        assert first.reference(example["input"]) == second.reference(example["input"]) == example["output"]


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"observed_until", "activity_types", "closing_types", "days", "users", "events"}
    zone = r"[+-]\d\d:[0-5]\d"
    types = data["activity_types"] + data["closing_types"]
    assert len(set(types)) == len(types) and max(len(data["activity_types"]), len(data["closing_types"])) <= 10
    assert data["days"] == sorted(set(data["days"])) and 1 <= len(data["days"]) <= 20
    assert all(type(n) is int and 0 <= n <= 100 for n in data["days"])
    ids = {user["id"] for user in data["users"]}
    assert len(ids) == len(data["users"]) <= 200 and len(data["events"]) <= 1000
    times = [data["observed_until"]]
    for event in data["events"]:
        assert set(event) == {"user", "type", "at"} and event["user"] in ids
        times.append(event["at"])
    zones = [at[19:] for at in times]
    for user in data["users"]:
        assert set(user) == {"id", "utc_offset"}
        zones.append(user["utc_offset"])
    for text in set(zones):
        assert re.fullmatch(zone, text, re.ASCII)
        assert timedelta(hours=-12) <= datetime.strptime(text, "%z").utcoffset() <= timedelta(hours=14)
    assert all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", at[:19], re.ASCII) for at in times)
    moments = [datetime.fromisoformat(at) for at in times]
    assert all(2001 <= at.year <= 2098 for at in moments)
    assert max(moments) - min(moments) <= timedelta(days=400)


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
    before = json.dumps(truth.inputs)
    for data, answer in zip(truth.inputs, answers, strict=True):
        assert_valid(data)
        assert second.reference(data) == answer
    assert json.dumps(truth.inputs) == before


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

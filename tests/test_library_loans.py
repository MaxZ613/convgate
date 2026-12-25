import copy
import json
import random
from datetime import date

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "library_loans"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

COUNT = "overdue = sum(is_open(due + n * DAY) for n in range(1, (last - due).days + 1))"
# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "loan period: borrowing day not counted": [
        ('period_end(date.fromisoformat(loan["borrowed"]), kind["days"])',
         'period_end(date.fromisoformat(loan["borrowed"]), kind["days"] + 1)')],
    "renewal period: request day not counted": [
        ('period_end(request, kind["renewal_days"])', 'period_end(request, kind["renewal_days"] + 1)')],
    "due date: not moved to an open day": [
        ("return next_open(first + (length - 1) * DAY)", "return first + (length - 1) * DAY")],
    "open_dates: ignored": [("text in opened or (", "(")],
    "closed_dates: ignored": [("text not in closed and ", "")],
    "renewal: counted from the due date": [
        ('period_end(request, kind["renewal_days"])', 'period_end(due + DAY, kind["renewal_days"])')],
    "renewal: may shorten the loan": [("due = max(due, period_end(", "due = max(date.min, period_end(")],
    "renewal: not counted if it changes nothing": [
        ("            renewals += 1\n",
         '            renewals += period_end(request, kind["renewal_days"]) > due\n')],
    "request after the due date: granted": [("if request > due:", "if False:")],
    "request on the due date: refused": [("if request > due:", "if request >= due:")],
    "max_renewals: ignored": [('renewals >= kind["max_renewals"]', "False")],
    "renewals: refused requests counted too": [('"renewals": renewals,', '"renewals": len(loan["requests"]),')],
    "reservation: ignored": [("if reserved < request:", "if False:")],
    "reservation: blocks on the same day": [("if reserved < request:", "if reserved <= request:")],
    "reservation: blocks earlier requests too": [("if reserved < request:", "if reserved < date.max:")],
    "return on a closed day: checked in that day": [
        ('next_open(date.fromisoformat(loan["returned"]))', 'date.fromisoformat(loan["returned"])')],
    "return on a closed day: not after today": [
        ('next_open(date.fromisoformat(loan["returned"]))', 'min(today, next_open(date.fromisoformat(loan["returned"])))')],
    "overdue days: closed days counted": [(COUNT, "overdue = max(0, (last - due).days)")],
    "overdue days: check-in day not counted": [("range(1, (last - due).days + 1)", "range(1, (last - due).days)")],
    "items still out: not overdue": [("if overdue <= data", 'if not loan["returned"] or overdue <= data')],
    "grace: exactly that many is too many": [('overdue <= data["grace"]', 'overdue < data["grace"]')],
    "grace: always taken off": [
        ('if overdue <= data["grace"]:\n            overdue = 0', 'overdue = max(0, overdue - data["grace"])')],
    "suspension: starts at check-in": [
        ("until[member] = begin + days * DAY", "until[member] = begin + (days - (begin == checked_in)) * DAY")],
    "suspension: runs beside the earlier one": [
        ("begin = max(checked_in, until.get(member, checked_in))\n        until[member] = begin + days * DAY",
         "until[member] = max(until.get(member, checked_in), checked_in + days * DAY)")],
    "suspension: open days only": [
        ("until[member] = begin + days * DAY",
         "until[member] = begin\n        for _ in range(days):\n            until[member] = next_open(until[member] + DAY)")],
    "suspension: items still out too": [('if loan["returned"] and overdue:', "if overdue:")],
    "suspension: over by today not listed": [
        ("for member, day in ranking]", "for member, day in ranking if day >= today]")],
    "suspended: earliest first": [("-pair[1].toordinal()", "pair[1].toordinal()")],
    "suspended: equal dates in reverse order of the name": [
        ("key=lambda pair: (-pair[1].toordinal(), pair[0]))", "key=lambda pair: (pair[1], pair[0]), reverse=True)")],
}

# Cases where two rules affect each other: {the case in words: the two swaps that must both change the same answer}
PAIRS = {
    "a closed return day and grace": (
        "return on a closed day: checked in that day", "grace: always taken off"),
    "a due date on a closed day and the limit for requests": (
        "due date: not moved to an open day", "request after the due date: granted"),
    "a renewal that changes nothing and the number of renewals": (
        "renewal: not counted if it changes nothing", "max_renewals: ignored"),
    "closed days while overdue and chained suspensions": (
        "overdue days: closed days counted", "suspension: runs beside the earlier one"),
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


def make(*loans, today="2024-03-31", **fields):
    """Each loan is a dict of what differs from a five-day loan of the 1st, a Friday in March 2024."""
    basis = {"member": "a", "kind": "book", "borrowed": "2024-03-01", "requests": [], "reserved": None, "returned": None}
    kinds = {"book": {"days": 5, "renewal_days": 4, "max_renewals": 2}}
    data = {"today": today, "grace": 0, "closed_weekdays": [], "closed_dates": [], "open_dates": [], "kinds": kinds}
    return data | fields | {"loans": [basis | loan for loan in loans]}


def march(*days):
    return [f"2024-03-{day:02}" for day in days]


def one(reference, loan, **fields):
    """(day of March on which it is due, renewals, overdue days)"""
    [row] = reference(make(loan, **fields))["loans"]
    return int(row["due"][-2:]), row["renewals"], row["overdue"]


@REFERENCES
def test_due_dates(reference):
    back = {"returned": "2024-03-01"}
    assert one(reference, back) == (5, 0, 0)  # the 5th is a Tuesday
    assert one(reference, back, closed_weekdays=[2, 3]) == (7, 0, 0)
    assert one(reference, back, closed_weekdays=[2, 3], open_dates=march(6)) == (6, 0, 0)
    assert one(reference, back, closed_weekdays=[3], closed_dates=march(5, 7)) == (8, 0, 0)


@REFERENCES
def test_renewals(reference):
    def due(*requests, **loan):
        return one(reference, {"requests": march(*requests), "returned": "2024-03-31"} | loan)[:2]

    assert due(5) == (8, 1)
    assert due(6) == (5, 0)
    assert due(8, 5) == (11, 2)
    assert due(2) == (5, 1)
    assert due(2, 3, 5) == (6, 2)
    assert due(4, reserved="2024-03-04") == (7, 1)
    assert due(4, 5, reserved="2024-03-04") == (7, 1)
    assert due(4, reserved="2024-03-03") == (5, 0)


@REFERENCES
def test_overdue_days(reference):
    def overdue(returned, **fields):
        return one(reference, {"returned": returned and f"2024-03-{returned:02}"}, **fields)[2]

    assert [overdue(day) for day in (4, 5, 6, 9)] == [0, 0, 1, 4]
    assert [overdue(day, grace=2) for day in (7, 8)] == [0, 3]
    assert [overdue(day, closed_weekdays=[6, 7]) for day in (8, 9, 10, 11)] == [3, 4, 4, 4]
    assert overdue(None, today="2024-03-11", closed_weekdays=[6, 7]) == 4
    assert overdue(9, today="2024-03-09", closed_weekdays=[6, 7]) == 4


@REFERENCES
def test_suspensions(reference):
    def until(*loans, **fields):
        rows = [{"member": member, "returned": f"2024-03-{day:02}"} for member, day in loans]
        return [(row["member"], row["until"][-5:]) for row in reference(make(*rows, **fields))["suspended"]]

    assert until(("a", 5)) == []
    assert until(("a", 8)) == [("a", "03-11")]
    assert until(("a", 8), ("a", 7)) == [("a", "03-12")]  # 8 and 9, then 10 to 12
    assert until(("a", 6), ("a", 9)) == [("a", "03-13")]  # 7, then 10 to 13
    assert until(("b", 8), ("a", 8), ("c", 9)) == [("c", "03-13"), ("a", "03-11"), ("b", "03-11")]
    assert reference(make({}))["suspended"] == []


GOOD_DATA = make({"returned": "2024-03-07"})
GOOD = {"loans": [{"due": "2024-03-05", "renewals": 0, "overdue": 2}], "suspended": [{"member": "a", "until": "2024-03-09"}]}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    row = GOOD["loans"][0]
    bad = [None, [], 3, "abc", {}, NESTED, GOOD["loans"], GOOD | {"extra": 1}, GOOD | {"loans": []}, GOOD | {"loans": None},
           GOOD | {"suspended": []}, GOOD | {"suspended": GOOD["suspended"] * 2}, GOOD | {"suspended": [["a", "2024-03-09"]]}]
    bad += [GOOD | {"loans": [row | change]} for change in (
        {"renewals": False}, {"renewals": None}, {"overdue": 2.0}, {"overdue": "2"}, {"due": "2024-3-5"}, {"due": None},
        {"more": 1}, {"overdue": 10**5000}, {"overdue": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"today", "grace", "closed_weekdays", "closed_dates", "open_dates", "kinds", "loans"}
    assert type(data["grace"]) is int and 0 <= data["grace"] <= 10
    weekdays = data["closed_weekdays"]
    assert len(set(weekdays)) == len(weekdays) <= 6 and set(weekdays) <= set(range(1, 8))
    closed, opened = data["closed_dates"], data["open_dates"]
    assert len(set(closed + opened)) == len(closed) + len(opened) and max(len(closed), len(opened)) <= 40
    assert 1 <= len(data["kinds"]) <= 6 and all(name.isalpha() and name.islower() for name in data["kinds"])
    for kind in data["kinds"].values():
        assert set(kind) == {"days", "renewal_days", "max_renewals"} and all(type(n) is int for n in kind.values())
        assert 1 <= kind["days"] <= 100 and 1 <= kind["renewal_days"] <= 100 and 0 <= kind["max_renewals"] <= 10
    dates = [data["today"], *closed, *opened]
    assert len(data["loans"]) <= 60
    for loan in data["loans"]:
        assert set(loan) == {"member", "kind", "borrowed", "requests", "reserved", "returned"}
        assert loan["kind"] in data["kinds"] and loan["member"].isalpha() and loan["member"].islower()
        assert 1 <= len(loan["member"]) <= 12
        requests, end = loan["requests"], loan["returned"]
        assert len(set(requests)) == len(requests) <= 10
        assert all(loan["borrowed"] < day <= data["today"] and (end is None or day < end) for day in requests)
        given = [day for day in (loan["reserved"], end) if day is not None]
        assert all(loan["borrowed"] <= day <= data["today"] for day in [loan["borrowed"], *given])
        dates += [loan["borrowed"], *requests, *given]
    days = [date.fromisoformat(day) for day in dates]
    assert [day.isoformat() for day in days] == dates
    assert 2000 <= min(days).year and max(days).year <= 2099 and (max(days) - min(days)).days <= 400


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
def right(truth):
    return [first.reference(data) for data in truth.inputs]


def test_truth_inputs_are_valid_and_the_references_leave_them_alone(truth):
    before = copy.deepcopy(truth.inputs)
    for data in truth.inputs:
        assert_valid(data)
        assert json.dumps(first.reference(data)) == json.dumps(second.reference(data))
    assert truth.inputs == before


@pytest.mark.parametrize("rule", RULES)
def test_every_rule_decides_at_least_60_truth_inputs(truth, right, rule):
    changed = without(RULES[rule])
    decided = sum(changed(data) != answer for data, answer in zip(truth.inputs, right))
    print(f"{rule}: {decided} of {len(truth.inputs)}")
    assert decided >= 60


@pytest.mark.parametrize("pair", PAIRS)
def test_every_pair_of_rules_meets_in_at_least_60_truth_inputs(truth, right, pair):
    one, other = (without(RULES[rule]) for rule in PAIRS[pair])
    met = 0
    for data, answer in zip(truth.inputs, right):
        rows = zip(answer["loans"], one(data)["loans"], other(data)["loans"])
        lists = answer["suspended"], one(data)["suspended"], other(data)["suspended"]
        met += any(a != row != b for row, a, b in rows) or lists[1] != lists[0] != lists[2]
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

import copy
import json
import random
import re
from datetime import date
from operator import ne

import pytest

from convgate.__main__ import main
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "loan_schedule"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])


def make(**changes):
    return {"principal": 120000, "rate": 1200, "start": "2023-12-31", "first_due": "2024-01-31", "every": 1, "count": 3,
            "holidays": [], "extras": [], **changes}


# Due on Wed 31 January, Thu 29 February and Sun 31 March; Good Friday sends the last one back to Thu 28 March.
# 30 days, then 29 (30 to 29 a month later), then 30.
DATA = make(holidays=["2024-03-29"], extras=[
    {"date": "2024-01-30", "amount": 10000},
    {"date": "2024-02-29", "amount": 5000},
    {"date": "2024-03-29", "amount": 7},
])
GOOD = [
    {"date": "2024-01-31", "extra": 10000, "interest": 1100, "principal": 40000, "balance": 70000},
    {"date": "2024-02-29", "extra": 5000, "interest": 677, "principal": 40000, "balance": 25000},
    {"date": "2024-03-28", "extra": 0, "interest": 250, "principal": 25000, "balance": 0},
]


@REFERENCES
def test_the_good_answer_worked_out_by_hand(reference):
    assert reference(DATA) == GOOD


@REFERENCES
def test_interest_days_by_hand(reference):
    def days(start, end):
        # At 36 % a year, a principal of 1000000 would cost 1000 a day; 18 % gives 500.
        data = make(principal=1000000, rate=1800, start=start, first_due=end, count=1)
        days, rest = divmod(reference(data)[0]["interest"], 500)
        assert rest == 0
        return days

    assert days("2023-01-30", "2023-01-31") == 0
    assert days("2023-01-29", "2023-01-31") == 2
    assert days("2023-02-28", "2023-03-31") == 30
    assert days("2024-02-28", "2024-03-31") == 33
    assert days("2024-02-29", "2024-03-01") == 1
    assert days("2023-02-28", "2024-02-29") == 359
    assert days("2023-04-30", "2023-05-30") == 30


@REFERENCES
def test_halves_and_the_early_end_by_hand(reference):
    def interest(principal):
        return reference(make(principal=principal, start="2024-01-10", first_due="2024-02-10", count=1))[0]["interest"]

    assert [interest(p) for p in (10049, 10050, 10051, 10150)] == [100, 100, 101, 102]
    rows = reference(make(extras=[{"date": "2024-02-05", "amount": 90000}]))
    assert rows[1:] == [{"date": "2024-02-29", "extra": 80000, "interest": 0, "principal": 0, "balance": 0}]


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"principal", "rate", "start", "first_due", "every", "count", "holidays", "extras"}
    limits = {"principal": (10000, 10**9), "rate": (0, 3000), "every": (1, 12), "count": (1, 60)}
    assert all(type(data[key]) is int and low <= data[key] <= high for key, (low, high) in limits.items())
    assert data["start"] < data["first_due"]
    assert len(set(data["holidays"])) == len(data["holidays"]) <= 10 and len(data["extras"]) <= 20
    for extra in data["extras"]:
        assert set(extra) == {"date", "amount"} and extra["date"] > data["start"]
        assert type(extra["amount"]) is int and 1 <= extra["amount"] <= 10**9
    for text in [data["start"], data["first_due"], *data["holidays"], *(extra["date"] for extra in data["extras"])]:
        assert date.fromisoformat(text).isoformat() == text and "2000" <= text[:4] <= "2099"
    due = date.fromisoformat(data["first_due"])
    assert due.year * 12 + due.month - 1 + data["every"] * (data["count"] - 1) < 2100 * 12


@CHECKS
def test_a_right_answer_passes_and_every_change_to_it_fails(check):
    assert check(DATA, GOOD) is None
    assert check(DATA, json.loads(json.dumps(GOOD))) is None
    for row in range(len(GOOD)):
        for key, value in GOOD[row].items():
            others = [None, [], f"{value}x", value + 1, float(value), True] if type(value) is int else [None, 1, "x"]
            for other in others:
                bad = copy.deepcopy(GOOD)
                bad[row][key] = other
                assert check(DATA, bad), (key, other)
            bad = copy.deepcopy(GOOD)
            del bad[row][key]
            assert check(DATA, bad)
        bad = copy.deepcopy(GOOD)
        bad[row]["more"] = 1
        assert check(DATA, bad)
    for bad in (None, {}, "abc", 3, [], GOOD[:-1], GOOD + GOOD[-1:], GOOD[::-1], [None] * len(GOOD), [[]] * len(GOOD)):
        assert check(DATA, bad)


def test_the_examples_are_right():
    for example in Task(FOLDER).examples:
        assert_valid(example["input"])
        assert first.check(example["input"], example["output"]) is None
        assert second.check(example["input"], example["output"]) is None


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
    return Truth(Task(FOLDER))  # stops with an error if the two references disagree anywhere


def test_truth_inputs_are_valid_and_left_alone(truth):
    before = copy.deepcopy(truth.inputs)
    for data in truth.inputs:
        assert_valid(data)
        first.reference(data), second.reference(data)
    assert truth.inputs == before


# Each rule turned off, or to its habitual version, by changing the text of check.py: {rule: [(old, new), ...]}.
RULES = {
    "due dates from the first": [
        ('        yield date(year, month, min(first.day, monthrange(year, month)[1]))',
         '        last = min(last if n else first.day, monthrange(year, month)[1])\n'
         '        yield date(year, month, last)'),
    ],
    "weekends move": [
        ('day.weekday() >= 5 or ',
         ''),
    ],
    "holidays move": [
        (' or day.isoformat() in holidays',
         ''),
    ],
    "back if in another month": [
        ('return after if after.month == due.month else next_working(due, -DAY)',
         'return after'),
    ],
    "interest between due dates": [
        ('_interest_days(before, due)',
         '_interest_days(before, day)'),
        ('before, previous_payment = due, day',
         'before, previous_payment = day, day'),
    ],
    "month end counts as 30": [
        ('if d1 == monthrange(one.year, one.month)[1]:',
         'if d1 == 31:'),
    ],
    "31 to 30 only after a 30": [
        ('d2 == 31 and d1 == 30',
         'd2 == 31'),
    ],
    "months of 30 days": [
        ('return 360 * (two.year - one.year) + 30 * (two.month - one.month) + d2 - d1',
         'return (two - one).days'),
    ],
    "interest half to even": [
        (' and whole % 2 == 1',
         ''),
    ],
    "part rounded down": [
        ('regular = balance // count',
         'regular = (2 * balance + count) // (2 * count)'),
    ],
    "part stays the same": [
        ('min(regular, balance)',
         'balance // (count - n + 1)'),
    ],
    "last payment takes the rest": [
        ('balance if n == count else min(regular, balance)',
         'min(regular, balance)'),
    ],
    "earlier extras lower the interest": [
        ('_half_even(balance * data["rate"]',
         '_half_even((balance + early) * data["rate"]'),
    ],
    "same-day extras after the interest": [
        ('previous_payment < when < day',
         'previous_payment < when <= day'),
        ('sum(amount for when, amount in extras if when == day)',
         '0'),
    ],
    "extras go by payment date": [
        ('previous_payment < when < day',
         'previous_payment < when < due'),
        ('sum(amount for when, amount in extras if when == day)',
         'sum(amount for when, amount in extras if when == due)'),
        ('before, previous_payment = due, day',
         'before, previous_payment = due, due'),
    ],
    "ends when the balance is 0": [
        ('        if balance == 0:\n            break\n',
         ''),
    ],
}
# Rules that affect each other: what goes wrong with both broken isn't just what goes wrong with each.
PAIRS = [
    ("due dates from the first", "month end counts as 30"),
    ("back if in another month", "interest between due dates"),
    ("extras go by payment date", "back if in another month"),
    ("part rounded down", "last payment takes the rest"),
]


def broken(*rules):
    """The reference of a copy of check.py in which these rules are broken."""
    source = (FOLDER / "check.py").read_text(encoding="utf-8")
    for rule in rules:
        for old, new in RULES[rule]:
            assert source.count(old) == 1, (rule, old)
            source = source.replace(old, new)
    module = {}
    exec(compile(source, " + ".join(rules), "exec"), module)
    return module["reference"]


@pytest.fixture(scope="module")
def answers(truth):
    """The right answers, and those with each one rule broken."""
    return {rule: [reference(data) for data in truth.inputs]
            for rule, reference in {None: first.reference, **{rule: broken(rule) for rule in RULES}}.items()}


def test_every_rule_decides_at_least_60_truth_inputs(answers):
    decided = {rule: sum(map(ne, answers[None], answers[rule])) for rule in RULES}
    print(*(f"{count:5} {rule}" for rule, count in decided.items()), sep="\n")
    assert min(decided.values()) >= 60


def slips(right, wrong):
    """The output fields, as (row, name), in which two answers differ."""
    def fields(answer):
        return {(n, name): value for n, row in enumerate(answer) for name, value in row.items()}

    one, two = fields(right), fields(wrong)
    return {field for field in one.keys() | two.keys() if one.get(field) != two.get(field)}


def test_pairs_of_rules_affect_each_other(truth, answers):
    """Inputs where two slips hide or cause each other: with both, other fields are wrong than with either alone."""
    joint = {}
    for one, two in PAIRS:
        both = map(broken(one, two), truth.inputs)
        joint[one, two] = sum(
            slips(right, ab) != slips(right, a) | slips(right, b)
            for right, a, b, ab in zip(answers[None], answers[one], answers[two], both)
        )
    print(*(f"{count:5} {one} / {two}" for (one, two), count in joint.items()), sep="\n")
    assert min(joint.values()) >= 60


def test_the_table(tmp_path, capsys):
    main(FOLDER, tmp_path, ["correct", "wrong/smoke"])
    rows = [re.split(r"  +", line) for line in capsys.readouterr().out.split("\n\n")[0].splitlines()[1:]]
    correct = [row for row in rows if row[0].startswith("correct/")]
    assert correct and all(row[1:] == ["right", "passes", "passes"] for row in correct)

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

FOLDER = TASKS / "invoice_run"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])


def line(quantity, price, product="p", tax_class="a"):
    return {"product": product, "quantity": quantity, "unit_price": price, "tax_class": tax_class}


def make(*invoices, discount=0, tiers=((None, 0),), minimum=0, rate=0):
    """Invoices given as (issued, line, line, ...), all of customer c."""
    return {
        "customers": [{"id": "c", "discount": discount}],
        "tiers": [{"up_to": up_to, "discount": percent} for up_to, percent in tiers],
        "tax_rates": {"a": rate, "b": 1000},
        "minimum": {"amount": minimum, "tax_class": "b"},
        "invoices": [{"id": f"i{n}", "customer": "c", "issued": issued, "lines": lines}
                     for n, (issued, *lines) in enumerate(invoices)],
    }


# i1 is newer. i0: 100 is topped up to 105, tax a is 12.5 up to 13, tax b is 0.5 up to 1. i1: tax -12.5 to -13.
DATA = make(("2024-01-01", line(1, 100)), ("2024-01-02", line(-1, 100)), minimum=105, rate=1250)
GOOD = [
    {"id": "i1", "top_up": 0, "net": -100, "taxes": [["a", -13]], "total": -113},
    {"id": "i0", "top_up": 5, "net": 105, "taxes": [["a", 13], ["b", 1]], "total": 119},
]


@REFERENCES
def test_discounts_by_hand(reference):
    def net(*lines, **options):
        return reference(make(("2024-01-01", *lines), **options))[0]["net"]

    tiers = ((10, 1000), (20, 2000), (None, 5000))
    assert [net(line(q, 100), tiers=tiers) for q in (10, 11, 20, 21)] == [900, 880, 1600, 1050]
    assert net(line(10, 100), line(1, 100), tiers=tiers) == 880  # one product, volume 11
    assert net(line(10, 100), line(1, 100, "q"), tiers=tiers) == 990  # two products
    assert net(line(11, 100), line(-1, 100), tiers=tiers) == 780  # still volume 11, and the credit is undiscounted
    assert net(line(1, 100), discount=1000, tiers=((None, 1000),)) == 81
    assert [net(line(1, price), discount=5000) for price in (1, 3, 5, 7)] == [1, 1, 3, 3]  # 0.5, 1.5, 2.5, 3.5 off
    assert [net(line(-1, price), discount=5000) for price in (1, 3)] == [-1, -1]


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"customers", "tiers", "tax_rates", "minimum", "invoices"}
    customers = [customer["id"] for customer in data["customers"]]
    assert len(set(customers)) == len(customers) <= 20
    bounds = [tier["up_to"] for tier in data["tiers"]]
    assert 1 <= len(bounds) <= 6 and bounds.pop() is None
    assert bounds == sorted(set(bounds)) and all(1 <= bound <= 10000 for bound in bounds)
    rates = data["tax_rates"]
    percents = [item["discount"] for item in data["customers"] + data["tiers"]] + list(rates.values())
    assert all(type(percent) is int and 0 <= percent <= 10000 for percent in percents)
    assert len(rates) <= 6 and data["minimum"]["tax_class"] in rates and 0 <= data["minimum"]["amount"] <= 1000000
    ids = [invoice["id"] for invoice in data["invoices"]]
    assert len(set(ids)) == len(ids) <= 40
    products = [line["product"] for invoice in data["invoices"] for line in invoice["lines"]]
    assert all(re.fullmatch("[a-z0-9]+", name) for name in [*ids, *customers, *rates, *products])
    for invoice in data["invoices"]:
        assert invoice["customer"] in customers and 1 <= len(invoice["lines"]) <= 12
        assert 2000 <= date.fromisoformat(invoice["issued"]).year <= 2099
        for item in invoice["lines"]:
            assert set(item) == {"product", "quantity", "unit_price", "tax_class"} and item["tax_class"] in rates
            assert type(item["quantity"]) is int and 1 <= abs(item["quantity"]) <= 10000
            assert type(item["unit_price"]) is int and 0 <= item["unit_price"] <= 1000000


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
    "tier bound included": [
        ('volume <= tier["up_to"]',
         'volume < tier["up_to"]'),
    ],
    "volume per product": [
        ('volumes[line["product"]]) if',
         'line["quantity"]) if'),
    ],
    "credits not in the volume": [
        ('            volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]\n',
         '            volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]\n'
         '    for line in lines:\n'
         '        if line["quantity"] < 0 and line["product"] in volumes:\n'
         '            volumes[line["product"]] += line["quantity"]\n'),
    ],
    "no tier for credits": [
        ('volumes[line["product"]]) if line["quantity"] > 0 else 0',
         'volumes.get(line["product"], -line["quantity"]))'),
    ],
    "customer discount on the rest": [
        ('_half_even(left, customer_discount)',
         '_half_even(gross, customer_discount)'),
    ],
    "customer discount on credits": [
        ('_half_even(left, customer_discount)',
         '(_half_even(left, customer_discount) if line["quantity"] > 0 else 0)'),
    ],
    "discounts half to even": [
        ('whole % 2 == 1',
         'amount > 0'),
    ],
    "each discount rounded": [
        ('        net = left - _half_even(left, customer_discount)\n',
         '        exact = gross * (10**8 - (10000 - rate) * (10000 - customer_discount))\n'
         '        whole, rest = divmod(exact, 10**8)\n'
         '        net = gross - whole - (2 * rest > 10**8 or 2 * rest == 10**8 and whole % 2 == 1)\n'),
    ],
    "top-up is taxed": [
        ('taxable.get(minimum["tax_class"], 0) + top_up',
         'taxable.get(minimum["tax_class"], 0)'),
    ],
    "no top-up for pure credits": [
        (' and volumes',
         ''),
    ],
    "tax on the class sum": [
        ('    taxable = {}\n',
         '    taxable, parts = {}, []\n'),
        ('        net = left - _half_even(left, customer_discount)\n',
         '        net = left - _half_even(left, customer_discount)\n'
         '        parts.append((line["tax_class"], net))\n'),
        ('    net = subtotal + top_up\n',
         '    parts.append((minimum["tax_class"], top_up))\n'
         '    rates = data["tax_rates"]\n'
         '    taxes = [[name, sum(_half_away(x, rates[name]) for other, x in parts if other == name)]\n'
         '             for name in sorted(taxable)]\n'
         '    net = subtotal + top_up\n'),
    ],
    "tax half away from zero": [
        ('_half_away(amount, data',
         '_half_even(amount, data'),
    ],
    "newest first": [
        ('reverse=True',
         'reverse=False'),
    ],
    "same day keeps the order": [
        ('own.sort(',
         'own.reverse()\n        own.sort('),
    ],
    "order of customers": [
        ('for customer in data["customers"]:',
         'for customer in sorted(data["customers"], key=lambda customer: customer["id"]):'),
    ],
}
# Rules that affect each other: what goes wrong with both broken isn't just what goes wrong with each.
PAIRS = [
    ("tier bound included", "credits not in the volume"),
    ("tier bound included", "volume per product"),
    ("customer discount on the rest", "discounts half to even"),
    ("top-up is taxed", "no top-up for pure credits"),
    ("tax on the class sum", "tax half away from zero"),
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

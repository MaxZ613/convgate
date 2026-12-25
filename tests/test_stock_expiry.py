import copy
import json
import random
from datetime import date

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "stock_expiry"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "month without a day: its first day": [("monthrange(year, month)[1]", "1")],
    "arrival: usable the same day": [("received[i] < day", "received[i] <= day")],
    "last day: not usable any more": [('last[i] - day >= order["min_days"]', 'last[i] - day > order["min_days"]')],
    "min_days: ignored": [('last[i] - day >= order["min_days"]', "last[i] >= day")],
    "hold: ignored": [("and not _on_hold(batch, day)", "")],
    "hold: held on the release day too": [('day < _day(batch["held_until"])', 'day <= _day(batch["held_until"])')],
    "hold: not released means no hold": [
        ('batch["held_until"] is None or day', 'batch["held_until"] is not None and day')],
    "no expiry: goes first": [("key=lambda i: (last[i],", "key=lambda i: (last[i] % NEVER,")],
    "same last day: the first listed goes first": [("(last[i], left[i], i)", "(last[i], i)")],
    "same last day: the most units go first": [("(last[i], left[i], i)", "(last[i], -left[i], i)")],
    "same last day: units on arrival decide": [("(last[i], left[i], i)", '(last[i], batches[i]["units"], i)')],
    "single batch: not preferred": [("single[:1] or usable", "usable")],
    "single batch: the smallest that is enough": [("single[:1]", "sorted(single, key=lambda i: left[i])[:1]")],
    "too large an order: gets what there is": [("< units:\n            continue", "< units:\n            pass")],
    "same date: smaller orders first": [
        ('key=lambda pair: pair[1]["date"]', 'key=lambda pair: (pair[1]["date"], pair[1]["units"])')],
    "orders: in the order listed, whatever the date": [
        ('sorted(enumerate(data["orders"]), key=lambda pair: pair[1]["date"])', 'enumerate(data["orders"])')],
    "count: after that day's orders": [("if day >= count_on:", "if day > count_on:")],
    "count: batches of that day included": [("if received[i] >= count_on:", "if received[i] > count_on:")],
    "count: last day today is expired": [("if last[i] < count_on:", "if last[i] <= count_on:")],
    "count: held units not on hand": [
        ('row["on_hand"] += left[i]', 'row["on_hand"] += 0 if _on_hold(batch, count_on) else left[i]')],
    "warning: one day more": [('last[i] < count_on + data["warn_days"]', 'last[i] <= count_on + data["warn_days"]')],
}

# Rules that affect each other.
PAIRS = {
    "fewest units left, and single batch": (
        "same last day: the first listed goes first", "single batch: not preferred"),
    "month's end, and the warning period": ("month without a day: its first day", "warning: one day more"),
    "min_days, and turning down": ("min_days: ignored", "too large an order: gets what there is"),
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


def batch(name, units, expires="2025-03-31", received="2025-03-01", held_from=None, held_until=None, product="p"):
    return {"id": name, "product": product, "received": received, "units": units, "expires": expires,
            "held_from": held_from, "held_until": held_until}


def make(batches, orders, count_on="2025-03-20", warn_days=0):
    """Orders are (day of March, units) or (day of March, units, min_days)."""
    rows = [{"product": "p", "date": f"2025-03-{day:02}", "units": units, "min_days": sum(rest)}
            for day, units, *rest in orders]
    return {"batches": batches, "orders": rows, "count_on": count_on, "warn_days": warn_days}


def picks(reference, batches, *orders, **fields):
    """Each order as text, such as "a3 b1"."""
    entries = reference(make(batches, orders, **fields))["orders"]
    return [entry and " ".join(f"{pick['id']}{pick['units']}" for pick in entry) for entry in entries]


@REFERENCES
def test_when_a_batch_can_be_used(reference):
    assert picks(reference, [batch("a", 9)], (1, 1), (2, 1)) == [[], "a1"]
    assert picks(reference, [batch("a", 9, "2025-03-10")], (10, 1), (10, 1, 1), (9, 1, 1), (11, 1)) == ["a1", [],
        "a1", []]
    assert picks(reference, [batch("a", 9, "2024-02", "2024-02-01")], (2, 1)) == [[]]
    held = batch("a", 9, held_from="2025-03-05", held_until="2025-03-08")
    assert picks(reference, [held], (4, 1), (5, 1), (7, 1), (8, 1)) == ["a1", [], [], "a1"]
    assert picks(reference, [held | {"held_until": None}], (4, 1), (19, 1)) == ["a1", []]


@REFERENCES
def test_which_batches_an_order_is_taken_from(reference):
    some = [batch("n", 9, None), batch("a", 5), batch("b", 3), batch("c", 3, "2025-03")]
    assert picks(reference, some, (2, 3)) == ["b3"]
    assert picks(reference, some, (2, 4)) == ["a4"]
    assert picks(reference, some, (2, 6)) == ["n6"]
    assert picks(reference, some, (2, 10)) == ["b3 c3 a4"]
    assert picks(reference, some, (2, 20)) == ["b3 c3 a5 n9"]
    assert picks(reference, some, (2, 21), (3, 1)) == [[], "b1"]
    assert picks(reference, some, (3, 1), (2, 3), (3, 3), (2, 3)) == ["a1", "b3", "a3", "c3"]


@REFERENCES
def test_the_count(reference):
    batches = [batch("a", 5, "2025-03-19"), batch("b", 6, "2025-03-20"), batch("c", 7, "2025-03-22"),
               batch("d", 8, "2025-03-23", held_from="2025-03-02"), batch("e", 9, None), batch("f", 1,
                     received="2025-03-20"),
               batch("g", 2, received="2025-03-20", product="a")]
    result = reference(make(batches, [(20, 1), (19, 1)], warn_days=3))
    assert result["orders"] == [None, [{"id": "a", "units": 1}]]
    assert result["stock"] == [{"product": "a", "on_hand": 0, "expiring": 0, "expired": 0},
                               {"product": "p", "on_hand": 30, "expiring": 13, "expired": 4}]
    assert reference(make([], [(2, 1)])) == {"orders": [[]], "stock": []}


GOOD_DATA = make([batch("a", 5)], [(2, 1), (20, 1), (3, 9)])
GOOD = {"orders": [[{"id": "a", "units": 1}], None, []],
        "stock": [{"product": "p", "on_hand": 4, "expiring": 0, "expired": 0}]}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    row, orders = GOOD["stock"][0], GOOD["orders"]
    bad = [None, [], 3, "abc", {}, NESTED, GOOD["orders"], GOOD | {"extra": 1}, GOOD | {"stock": []},
           GOOD | {"stock": None},
           GOOD | {"orders": orders[:2]}, GOOD | {"orders": [orders[0], [], []]}, GOOD | {"orders": [orders[0], None,
                                    None]},
           GOOD | {"orders": [[{"id": "a", "units": True}], None, []]}, GOOD | {"orders": [[{"id": "a"}], None, []]}]
    bad += [GOOD | {"stock": [row | change]} for change in (
        {"on_hand": 4.0}, {"on_hand": 5}, {"expired": False}, {"expired": None}, {"product": "P"}, {"more": 1},
        {"on_hand": 10**5000}, {"on_hand": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def is_name(text):
        return 1 <= len(text) <= 20 and set(text) <= set("abcdefghijklmnopqrstuvwxyz0123456789-")

    def is_day(text):
        return str(date.fromisoformat(text)) == text and "2000-01-01" <= text <= "2099-12-31"

    assert set(data) == {"batches", "orders", "count_on", "warn_days"}
    assert is_day(data["count_on"]) and type(data["warn_days"]) is int and 0 <= data["warn_days"] <= 1000
    assert len(data["batches"]) <= 100 and len(data["orders"]) <= 100
    assert len({row["id"] for row in data["batches"]}) == len(data["batches"])
    for row in data["batches"]:
        assert set(row) == {"id", "product", "received", "units", "expires", "held_from", "held_until"}
        assert is_name(row["id"]) and is_name(row["product"]) and is_day(row["received"])
        assert type(row["units"]) is int and 1 <= row["units"] <= 10_000
        assert row["expires"] is None or is_day(row["expires"] + "-01" * (len(row["expires"]) == 7))
        assert row["held_from"] is None or is_day(row["held_from"])
        assert row["held_until"] is None or (is_day(row["held_until"]) and row["held_from"] < row["held_until"])
    for row in data["orders"]:
        assert set(row) == {"product", "date", "units", "min_days"} and is_name(row["product"]) and is_day(row["date"])
        assert type(row["units"]) is int and 1 <= row["units"] <= 10_000
        assert type(row["min_days"]) is int and 0 <= row["min_days"] <= 1000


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
    """Inputs on which slipping in both rules gives another answer than slipping in either one alone."""
    one, other = PAIRS[pair]
    slips = [without(RULES[one]), without(RULES[other]), without(RULES[one] + RULES[other])]
    met = 0
    for data in truth.inputs:
        alone, also_alone, both = (json.dumps(slip(data)) for slip in slips)
        met += both not in (alone, also_alone)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

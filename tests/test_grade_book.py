import copy
import json
import random
from datetime import date

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "grade_book"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

EXCUSED = '    if mark["excused"]:\n        return None\n'
KEY = '(points / assignment["max"], -assignment["max"], place, points)'
RESULT = "result = (sum(row[3] for row in kept) + bonus) / sum(-row[1] for row in kept)"
NUMBER = 'number = min(category["drop"], max(len(regular) - 1, 0))'
# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "excused: counts as 0": [(EXCUSED, '    if mark["excused"]:\n        return Fraction(0)\n')],
    "excused: ignored if there are points": [(EXCUSED, '    if mark["excused"] and not mark["points"]:\n        return None\n')],
    "missing: left out": [('Fraction(0) if assignment["due"] < data["as_of"] else None', "None")],
    "missing: 0 before it is due": [('Fraction(0) if assignment["due"] < data["as_of"] else None', "Fraction(0)")],
    "missing: 0 on the due date": [('assignment["due"] < data["as_of"]', 'assignment["due"] <= data["as_of"]')],
    "late: no deduction": [("max(days, 0) * ", "0 * ")],
    "late: once, not per day": [("max(days, 0) * ", "(days > 0) * ")],
    "late: percent of the points": [
        ('Fraction(data["late_percent"] * assignment["max"], 100)', 'Fraction(data["late_percent"] * mark["points"], 100)')],
    "late: down to 0, not to half": [('Fraction(mark["points"], 2)', 'mark["points"]')],
    "late: at most half of max": [
        ('min(deduction, Fraction(mark["points"], 2))',
         'min(deduction, Fraction(assignment["max"], 2), Fraction(mark["points"]))')],
    "drop: none": [(NUMBER, "number = 0")],
    "drop: fewest points instead of lowest share": [(KEY, KEY.replace('points / assignment["max"]', "points"))],
    "drop: by the points before the deduction": [
        (KEY, KEY.replace('points / assignment["max"]',
                          'Fraction(marks.get((student, assignment["id"]), {"points": 0})["points"], assignment["max"])'))],
    "drop: equal shares, the lower max first": [
        (KEY, KEY.replace('-assignment["max"], place', 'assignment["max"], place')),
        ("sum(-row[1] for row in kept)", "sum(row[1] for row in kept)")],
    "drop: equal marks, the later one first": [
        (KEY, KEY.replace("place", "-place")), ("sorted(row[2] for row in dropped)", "sorted(-row[2] for row in dropped)")],
    "drop: all, if there are few": [(NUMBER, 'number = category["drop"]')],
    "drop: none, if there are few": [(NUMBER, 'number = category["drop"] * (len(regular) > category["drop"])')],
    "drop: missing work not dropped": [
        (NUMBER, "gone = [row for row in regular if (student, data['assignments'][row[2]]['id']) not in marks]\n"
                 "        regular = [row for row in regular if row not in gone]\n        "
         + 'number = min(category["drop"], max(len(regular) + len(gone) - 1, 0), len(regular))'),
        ("kept = regular[:number], regular[number:]", "kept = regular[:number], regular[number:] + gone")],
    "drop: excused work uses up a drop": [
        (NUMBER, 'number = min(max(category["drop"] - sum(mark["excused"] and mark["student"] == student and any('
                 'a["id"] == mark["assignment"] and a["category"] == category["name"] for a in data["assignments"])'
                 ' for mark in data["marks"]), 0), max(len(regular) - 1, 0))')],
    "result: mean of the shares": [
        (RESULT, "result = (sum(row[0] for row in kept) + bonus / 100) / len(kept)")],
    "bonus: max is counted": [
        ("                bonus += points\n", '                bonus += points\n                extra += assignment["max"]\n'),
        ("regular, bonus = [], 0", "regular, bonus, extra = [], 0, 0"),
        (RESULT, RESULT.replace("sum(-row[1] for row in kept)", "(sum(-row[1] for row in kept) + extra)"))],
    "bonus: not counted": [("                bonus += points\n", "                pass\n")],
    "bonus: dropped like a regular mark": [
        ("                bonus += points\n            else:\n                regular.append(",
         "                pass\n            if True:\n                regular.append("),
        ("        if kept:\n", '        if any(not data["assignments"][row[2]]["bonus"] for row in kept):\n'),
        (RESULT, RESULT.replace(
            "sum(-row[1] for row in kept)",
            'sum(-row[1] for row in kept if not data["assignments"][row[2]]["bonus"])'))],
    "bonus: enough for a result by itself": [
        ("        result = None\n", "        result = Fraction(1) if bonus and not kept else None\n")],
    "result: may be above 100 percent": [("min(result, Fraction(1))", "result")],
    "total: a category without a result counts as 0": [
        ("        result = None\n", '        result = None\n        weights += category["weight"] * (not kept)\n')],
    "total: categories count equally": [
        ('category["weight"] * result', "result"), ('weights += category["weight"]', "weights += 1")],
    "total: from the rounded results": [
        ('weighted += category["weight"] * result', 'weighted += category["weight"] * Fraction(_tenths(result), 1000)')],
    "tenths: rounded down": [("(share * 2000 + 1) // 2", "share * 1000 // 1")],
    "tenths: half to even": [("(share * 2000 + 1) // 2", "round(Fraction(share * 1000))")],
    "grade: from the rounded total": [('row["from"] <= total * 100', 'row["from"] * 10 <= _tenths(total)')],
    "grade: limit not included": [
        ('row["from"] <= total * 100', 'row["from"] < total * 100 or row["from"] == 0')],
    "minimum: ignored": [("                steps += 1\n", "                pass\n")],
    "minimum: one step at most": [("steps += 1", "steps = 1")],
    "minimum: exactly on it is below": [
        ('result * 100 < category["minimum"]', 'result * 100 <= category["minimum"]')],
    "minimum: compared with the rounded result": [
        ('result * 100 < category["minimum"]', '_tenths(result) < category["minimum"] * 10')],
    "minimum: straight to the last grade": [("place + steps", 'place + steps * len(data["grades"])')],
}

# Cases where two rules affect each other: {the case in words: the two swaps that must both change the answer}
PAIRS = {
    "late work and which mark is dropped": ("late: no deduction", "drop: by the points before the deduction"),
    "excused work and the mark that is kept": ("excused: counts as 0", "drop: all, if there are few"),
    "bonus points and the limit of 100 percent": ("bonus: not counted", "result: may be above 100 percent"),
    "left out categories and the minimum": ("total: a category without a result counts as 0", "minimum: ignored"),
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


def make(*rows, drop=0, weights=(1, 1), minimum=(0, 0), late_percent=10, limits=(90, 50)):
    """Rows are (category, max, points or None, a dict of what else differs) for one student; all work is due on the 10th."""
    assignments, marks = [], []
    for number, (category, top, points, *rest) in enumerate(rows):
        extra = rest[0] if rest else {}
        due = f"2024-03-{extra.get('due', 10):02}"
        assignments.append(
            {"id": f"a{number}", "category": category, "max": top, "due": due, "bonus": extra.get("bonus", False)})
        if points is not None:
            marks.append({"student": "s", "assignment": f"a{number}", "points": points,
                          "submitted": f"2024-03-{extra.get('on', 10):02}", "excused": extra.get("excused", False)})
    return {
        "as_of": "2024-03-20", "late_percent": late_percent,
        "categories": [{"name": name, "weight": weight, "drop": drop, "minimum": least}
                       for name, weight, least in zip("xy", weights, minimum)],
        "assignments": assignments, "grades": [{"grade": g, "from": n} for g, n in zip("ABCDEF", [*limits, 0])],
        "students": ["s"], "marks": marks,
    }


def category(reference, *rows, **fields):
    """The result of category x, and the numbers of the dropped marks."""
    entry = reference(make(*[("x", *row) for row in rows], **fields))[0]["categories"][0]
    return entry["result"], "".join(name[1:] for name in entry["dropped"])


@REFERENCES
def test_marks(reference):
    def result(*row):
        return category(reference, (10, 10), row)[0]

    assert result(10, 5) == 750
    assert result(10, 5, {"excused": True}) == 1000
    assert result(10, None) == 500
    assert [result(10, None, {"due": day}) for day in (19, 20, 21)] == [500, 1000, 1000]
    assert [result(10, 6, {"on": day}) for day in (9, 10, 11, 12, 13, 14, 19)] == [800, 800, 750, 700, 650, 650, 650]
    assert result(10, 6, {"due": 25, "on": 1}) == 800


@REFERENCES
def test_dropped_marks(reference):
    assert category(reference, (10, 5), (100, 40), (10, 9), drop=1) == (700, "1")
    assert category(reference, (10, 5), (20, 10), (20, 10), (10, 9), drop=1) == (600, "1")
    assert category(reference, (10, 5), (20, 10), (20, 10), (10, 9), drop=2) == (700, "12")
    assert category(reference, (10, 5), (10, None), (10, 4), drop=5) == (500, "12")
    assert category(reference, (10, 5), (10, 1, {"excused": True}), drop=1) == (500, "")
    assert category(reference, (10, 5), (10, 0, {"bonus": True}), drop=1) == (500, "")


@REFERENCES
def test_category_results(reference):
    assert category(reference, (10, 10), (30, 0)) == (250, "")
    assert category(reference, (10, 7), (10, 2, {"bonus": True})) == (900, "")
    assert category(reference, (10, 7), (10, 4, {"bonus": True})) == (1000, "")
    assert category(reference, (10, 7, {"bonus": True})) == (None, "")
    assert category(reference) == (None, "")


@REFERENCES
def test_total_and_grade(reference):
    def total(x, y, **fields):
        rows = [(name, *mark) for name, mark in (("x", x), ("y", y)) if mark]
        row = reference(make(*rows, **fields))[0]
        return row["total"], row["grade"]

    assert total((10, 10), (10, 5), weights=(3, 1)) == (875, "B")
    assert total((10, 10), None, weights=(3, 1)) == (1000, "A")
    assert total(None, None) == (None, None)
    assert total((10, 9), (10, 9)) == (900, "A")
    assert total((80, 1), None) == (13, "C")  # 1.25 percent
    assert total((10, 10), (10, 8), minimum=(0, 80)) == (900, "A")
    assert total((10, 10), (10, 8), minimum=(0, 81)) == (900, "B")
    assert total((10, 9), (10, 9), minimum=(91, 91)) == (900, "C")
    assert total((10, 9), (10, 9), minimum=(91, 91), limits=(90,)) == (900, "B")


@REFERENCES
def test_the_grade_uses_the_exact_total(reference):
    row = reference(make(("x", 100, 90), ("y", 100, 90), ("y", 99, 89), weights=(1, 1)))[0]
    assert (row["total"], row["grade"]) == (900, "B")  # 89.97 percent
    row = reference(make(("x", 100, 90), ("x", 99, 89), minimum=(90, 0)))[0]
    assert (row["categories"][0]["result"], row["grade"]) == (899, "C")


GOOD_DATA = make(("x", 10, 9), ("x", 10, 5), drop=1)
GOOD = [{"student": "s", "total": 900, "grade": "A",
         "categories": [{"name": "x", "result": 900, "dropped": ["a1"]}, {"name": "y", "result": None, "dropped": []}]}]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    row = GOOD[0]
    x, y = row["categories"]
    bad = [None, [], 3, "abc", {}, NESTED, row, GOOD * 2]
    bad += [[row | change] for change in (
        {"total": 900.0}, {"total": "900"}, {"total": None}, {"total": 10**5000}, {"grade": None}, {"grade": "B"}, {"more": 1},
        {"categories": NESTED}, {"categories": [y, x]}, {"categories": [x]}, {"categories": None},
        {"categories": [x | {"dropped": []}, y]}, {"categories": [x | {"dropped": None}, y]},
        {"categories": [x | {"dropped": [1]}, y]}, {"categories": [x | {"result": True}, y]},
        {"categories": [x, y | {"result": 0}]})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def names(some, least, most):
        assert least <= len(set(some)) == len(some) <= most
        assert all(1 <= len(name) <= 12 and name.isascii() and name.isalnum() for name in some)

    def whole(number, least, most):
        assert type(number) is int and least <= number <= most

    def day(text):
        assert date.fromisoformat(text).isoformat() == text and "2000" <= text[:4] <= "2099"

    assert set(data) == {"as_of", "late_percent", "categories", "assignments", "grades", "students", "marks"}
    day(data["as_of"])
    whole(data["late_percent"], 0, 100)
    names(data["students"], 1, 30)
    names([entry["name"] for entry in data["categories"]], 1, 6)
    for entry in data["categories"]:
        assert set(entry) == {"name", "weight", "drop", "minimum"}
        whole(entry["weight"], 1, 100), whole(entry["drop"], 0, 10), whole(entry["minimum"], 0, 100)
    names([entry["id"] for entry in data["assignments"]], 0, 40)
    for entry in data["assignments"]:
        assert set(entry) == {"id", "category", "max", "due", "bonus"} and type(entry["bonus"]) is bool
        assert entry["category"] in [category["name"] for category in data["categories"]]
        whole(entry["max"], 1, 100), day(entry["due"])
    names([entry["grade"] for entry in data["grades"]], 1, 10)
    limits = [entry["from"] for entry in data["grades"]]
    assert limits == sorted(set(limits), reverse=True) and limits[0] <= 100 and limits[-1] == 0
    tops = {entry["id"]: entry["max"] for entry in data["assignments"]}
    assert len({(mark["student"], mark["assignment"]) for mark in data["marks"]}) == len(data["marks"])
    for mark in data["marks"]:
        assert set(mark) == {"student", "assignment", "points", "submitted", "excused"} and type(mark["excused"]) is bool
        assert mark["student"] in data["students"]
        whole(mark["points"], 0, tops[mark["assignment"]]), day(mark["submitted"])
        assert mark["submitted"] <= data["as_of"]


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
        met += any(a != row != b for row, a, b in zip(answer, one(data), other(data)))
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

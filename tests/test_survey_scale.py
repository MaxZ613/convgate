import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "survey_scale"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "reversed: highest + 1 - answer": [('data["lowest"] + data["highest"] - valid[i]', '1 + data["highest"] - valid[i]')],
    "reversed: ignored": [
        ('turned = data["items"][i]["reversed"]', "turned = False")],
    "out of range: counted as answers": [
        (' and data["lowest"] <= answer <= data["highest"]', "")],
    "several sheets: always the last": [("len(valid) >= len(rival[1])", "True")],
    "several sheets: first of equally full ones": [("len(valid) >= len(rival[1])", "len(valid) > len(rival[1])")],
    "missing: only fewer than max_missing": [('> data["max_missing"]', '>= max(1, data["max_missing"])')],
    "missing: no limit": [('len(items) - len(scores) > data["max_missing"]', "False")],
    "missing: limit for the whole sheet": [
        ("len(items) - len(scores) > ", 'len(data["items"]) - len(valid) > ')],
    "missing: not replaced": [("Fraction(sum(scores), len(scores)) * len(items)", "Fraction(sum(scores))")],
    "missing: replaced by the middle of the range": [
        ("Fraction(sum(scores), len(scores)) * len(items)",
         'sum(scores) + (len(items) - len(scores)) * Fraction(data["lowest"] + data["highest"], 2)')],
    "score: half to even": [("floor(exact + Fraction(1, 2))", "round(exact)")],
    "score: rounded down": [("floor(exact + Fraction(1, 2))", "floor(exact)")],
    "band: a cut belongs to the band above": [("cut < shown", "cut <= shown")],
    "band: from the exact score": [("cut < shown", "cut < exact")],
    "flat: after reversing": [
        ("len(set(valid.values())) == 1",
         'len({data["lowest"] + data["highest"] - a if data["items"][i]["reversed"] else a for i, a in valid.items()}) == 1')],
    "flat: more than flat_from": [('len(valid) >= data["flat_from"]', 'len(valid) > data["flat_from"]')],
    "flat: only without missing answers": [
        ('len(valid) >= data["flat_from"]', 'len(valid) == len(data["items"]) >= data["flat_from"]')],
    "flat: kept in the statistics": [("if not flat:", "if True:")],
    "flat: no scores": [("if exact is None:", "if exact is None or flat:")],
    "statistics: of the scores shown": [("counted[k].append(exact)", "counted[k].append(shown)")],
    "variance: divided by n": [
        ("/ Fraction(n - 1) if n > 1", "/ Fraction(n) if n > 1")],
    "people: in the order of their first sheets": [
        ("(place, valid)\n", "(rival[0] if rival else place, valid)\n")],
    "scales: in alphabetical order": [
        ('list(dict.fromkeys(item["scale"] for item in data["items"]))', 'sorted({item["scale"] for item in data["items"]})')],
}

# Rules that affect each other: {the case in words: two changes from above}
PAIRS = {
    "reversing and replacing missing answers": ("reversed: ignored", "missing: not replaced"),
    "rounding and the cuts": ("score: rounded down", "band: a cut belongs to the band above"),
    "which sheet is used and who is flat": ("several sheets: always the last", "flat: kept in the statistics"),
    "codes as answers and the limit on missing ones": ("out of range: counted as answers", "reversed: ignored"),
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


def make(items, *sheets, **fields):
    """Items are written "a -a b", with - for reversed. Sheets are (person, answer, answer, ...)."""
    rows = [{"scale": name.strip("-"), "reversed": name[0] == "-"} for name in items.split()]
    data = {"lowest": 1, "highest": 5, "items": rows, "max_missing": 1, "flat_from": 40, "cuts": [],
            "sheets": [{"person": person, "answers": answers} for person, *answers in sheets]}
    return data | fields


def scores(reference, *args, **fields):
    return [[score and score["score"] for score in person["scores"]] for person in reference(make(*args, **fields))["people"]]


@REFERENCES
def test_scores(reference):
    assert scores(reference, "a -a b", ("p", 2, 1, 4)) == [[7, 4]]
    assert scores(reference, "a -a", ("p", 0, 1), lowest=0, highest=4) == [[3]]
    assert scores(reference, "a a a", ("p", 2, 3, None), ("q", 1, 6, 2), ("r", None, 0, 3)) == [[8], [5], [None]]
    assert scores(reference, "a b", ("p", None, 3)) == [[None, 3]]


@REFERENCES
def test_one_sheet_per_person(reference):
    sheets = [("p", 1, 1), ("q", 2, 2), ("p", 3, 3), ("p", 5, 9), ("q", None, 4)]
    out = reference(make("a a", *sheets))
    assert [(person["person"], person["scores"][0]["score"]) for person in out["people"]] == [("q", 4), ("p", 6)]


@REFERENCES
def test_bands(reference):
    out = reference(make("a a a", ("p", 1, 2, 2), ("q", 2, 3, None), ("r", 5, 5, 5), cuts=[5, 7, 14]))
    assert [person["scores"][0] for person in out["people"]] == [
        {"score": 5, "band": 0}, {"score": 8, "band": 2}, {"score": 15, "band": 3}]


@REFERENCES
def test_flat_sheets_and_statistics(reference):
    sheets = [("p", 3, 3, None), ("q", 2, 4, 2), ("r", 1, 2, None), ("s", 3, None, None)]
    out = reference(make("a -a a", *sheets, flat_from=2))
    assert [person["flat"] for person in out["people"]] == [True, False, False, False]
    assert out["people"][0]["scores"] == [{"score": 9, "band": 0}]
    assert out["scales"] == [{"scale": "a", "n": 2, "mean": [27, 4], "variance": [9, 8]}]  # of 6 and 15/2
    none = {"scale": "a", "n": 0, "mean": None, "variance": None}
    assert reference(make("a")) == {"people": [], "scales": [none]}
    assert reference(make("a", ("p", 2)))["scales"] == [none | {"n": 1, "mean": [2, 1]}]
    assert reference(make("a", ("p", 2), ("q", 2)))["scales"] == [none | {"n": 2, "mean": [2, 1], "variance": [0, 1]}]


GOOD_DATA = make("a a", ("p", 1, 2), ("q", 4, 4))
SCORE = {"score": 3, "band": 0}
PEOPLE = [{"person": "p", "flat": False, "scores": [SCORE]}, {"person": "q", "flat": False, "scores": [{"score": 8, "band": 0}]}]
SCALE = {"scale": "a", "n": 2, "mean": [11, 2], "variance": [25, 2]}
GOOD = {"people": PEOPLE, "scales": [SCALE]}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, [], 3, "abc", {}, NESTED, GOOD | {"extra": 1}, GOOD | {"people": PEOPLE[:1]}, GOOD | {"people": PEOPLE[::-1]},
           GOOD | {"people": None}, GOOD | {"scales": []}]
    bad += [GOOD | {"scales": [SCALE | change]} for change in (
        {"mean": 5.5}, {"mean": [22, 4]}, {"mean": [11.0, 2]}, {"mean": None}, {"n": 2.0}, {"variance": [25, 4]},
        {"variance": [-25, -2]}, {"variance": NESTED}, {"n": 10**5000})]
    bad += [GOOD | {"people": [PEOPLE[0] | change, PEOPLE[1]]} for change in (
        {"flat": 0}, {"flat": None}, {"scores": []}, {"scores": [None]}, {"scores": [SCORE | {"band": False}]},
        {"scores": [SCORE | {"score": 3.0}]}, {"more": 1})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def name(text):
        return 1 <= len(text) <= 12 and set(text) <= set("abcdefghijklmnopqrstuvwxyz")

    assert set(data) == {"lowest", "highest", "items", "sheets", "max_missing", "flat_from", "cuts"}
    assert all(type(data[key]) is int for key in ("lowest", "highest", "max_missing", "flat_from"))
    assert 0 <= data["lowest"] <= 9 and data["lowest"] < data["highest"] <= 10
    assert 0 <= data["max_missing"] <= 40 and 1 <= data["flat_from"] <= 40
    assert 1 <= len(data["items"]) <= 40 and len(data["sheets"]) <= 100 and len(data["cuts"]) <= 10
    assert data["cuts"] == sorted(set(data["cuts"])) and all(type(cut) is int and 0 <= cut <= 400 for cut in data["cuts"])
    for item in data["items"]:
        assert set(item) == {"scale", "reversed"} and name(item["scale"]) and type(item["reversed"]) is bool
    for sheet in data["sheets"]:
        assert set(sheet) == {"person", "answers"} and name(sheet["person"]) and len(sheet["answers"]) == len(data["items"])
        assert all(answer is None or (type(answer) is int and 0 <= answer <= 99) for answer in sheet["answers"])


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
    """Both rules changed at once gives another answer than either change alone, and than none."""
    one, other = (RULES[name] for name in PAIRS[pair])
    versions = [first.reference, without(one), without(other), without([*one, *other])]
    met = 0
    for data in truth.inputs:
        right, a, b, both = (version(data) for version in versions)
        met += both not in (right, a, b)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

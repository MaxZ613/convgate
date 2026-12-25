import copy
import json
import random
import re
from datetime import date, timedelta

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "version_pick"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "order: parts compared as text": [("[int(part) for part in number", "[part for part in number"),
                                      ("[0] * (4", '["0"] * (4')],
    "order: missing parts lower than 0": [("[0] * (4", "[-1] * (4")],
    "order: fix below the plain version": [('"": 3, "fix": 4', '"": 4, "fix": 3')],
    "order: stages by the alphabet": [('"preview": 0, "beta": 1, "rc": 2', '"preview": 1, "beta": 0, "rc": 2')],
    "order: no counter is 0": [("or 1)", "or 0)")],
    "from: V itself left out": [("return key >= bound", "return key > bound")],
    "below: V itself included": [("return key < bound and", "return key <= bound and")],
    "below: unfinished versions of V included": [(" and not early", "")],
    "below: they are left out for every V": [('bound[1] == STAGES[""] and ', "")],
    "upto: V.x is higher than V": [("key[0][:length] <= bound[0][:length]", "key <= bound")],
    "upto: written zeros ignored": [
        ('limit["version"].count(".") + 1', 'len(limit["version"].replace(".0", "").split("."))')],
    "not: the whole number": [("return key != bound", "return key[0] != bound[0]")],
    "unfinished: always on offer": [("key[1] < UNFINISHED and key[0] not in opened", "False")],
    "unfinished: never on offer": [(" and key[0] not in opened", "")],
    "unfinished: any from limit opens all": [("key[0] not in opened", "not opened")],
    "withdrawn: always ruled out": [(" and key != current", "")],
    "withdrawn: not looked at": [('release["withdrawn"] and key != current', "False")],
    "waiting: exactly wait days is enough": [('age > data["wait"]', 'age >= data["wait"]')],
    "waiting: fix releases too": [(' or key[1] == STAGES["fix"]', "")],
    "pick: the highest line": [("max(lines) if current is None else min(lines)", "max(lines)")],
    "pick: only in the line of current": [
        ("max(lines) if current is None else min(lines)", "max(lines) if current is None else current[0][0]"),
        ("pick = _entry(max(inside, ", "pick = inside and _entry(max(inside, "),
        ('"pick": pick}', '"pick": pick or None}')],
    "pick: may be lower than current": [('current is None or _key(release["version"]) >= current', "True")],
    "pick: lowest build of equal versions": [
        ('(_key(release["version"]), release["build"])', '(_key(release["version"]), -release["build"])')],
    "offered: equal versions by build, highest first": [
        ('offered.sort(key=lambda release: release["build"])', 'offered.sort(key=lambda release: -release["build"])')],
    "offered: without those lower than current": [
        ("_entry(release) for release in offered", "_entry(release) for release in taking_part")],
}

# Rules that affect each other: {the case in words: two changes from above}
PAIRS = {
    "unfinished versions opened by from and closed by below": (
        "unfinished: always on offer", "below: unfinished versions of V included"),
    "which releases are on offer and the lowest line": ("unfinished: always on offer", "pick: the highest line"),
    "parts that are not written and equal versions": (
        "order: missing parts lower than 0", "pick: lowest build of equal versions"),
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


def make(versions, limits="", current=None, **fields):
    """Versions are "1.2 1.3@4!": @ for the days since the release (100 if not given), ! for withdrawn.

    Builds are 1, 2, 3 and so on. Limits are "from 1.2, not 1.3".
    """
    releases = []
    for build, text in enumerate(versions.split(), 1):
        version, _, age = text.strip("!").partition("@")
        released = date(2025, 3, 1) - timedelta(days=int(age or 100))
        releases.append({"version": version, "build": build, "released": released.isoformat(), "withdrawn": text[-1] == "!"})
    rows = [dict(zip(("kind", "version"), limit.split())) for limit in limits.split(",") if limit]
    return {"releases": releases, "limits": rows, "current": current, "today": "2025-03-01", "wait": 7} | fields


def offered(reference, *args, **fields):
    return " ".join(row["version"] for row in reference(make(*args, **fields))["offered"])


def pick(reference, *args, **fields):
    row = reference(make(*args, **fields))["pick"]
    return row and (row["version"], row["build"])


@REFERENCES
def test_the_order(reference):
    opened = "from 1.0-preview"
    assert offered(reference, "1.0-rc 1.0-fix 1.0 1.0-beta10 1.0-beta9 1.0-preview2", opened) == (
        "1.0-fix 1.0 1.0-rc 1.0-beta10 1.0-beta9 1.0-preview2")
    assert offered(reference, "1.9 1.10 1.9.0.1 2 0.999") == "2 1.10 1.9.0.1 1.9 0.999"
    assert offered(reference, "1.0-rc1 1 1.0-rc 1.0.0 1.0-rc2", opened) == "1 1.0.0 1.0-rc2 1.0-rc1 1.0-rc"


@REFERENCES
def test_limits(reference):
    assert offered(reference, "1.2 1.3 1.2-fix 1.1", "from 1.2.0") == "1.3 1.2-fix 1.2"
    assert offered(reference, "1.9 2.0 2.0-rc 2-beta", "from 2.0-beta, below 3") == "2.0 2.0-rc 2-beta"
    assert offered(reference, "1.9 2.0 2.0-rc", "from 1.0,from 1.9,below 2.0") == "1.9"
    assert offered(reference, "2.0-beta 2.0-rc 2.0-rc2", "from 2.0-beta,below 2.0-rc2") == "2.0-rc 2.0-beta"
    assert offered(reference, "2.0 2.0-rc 2.0-fix", "from 2.0-beta,below 2.0-fix") == "2.0 2.0-rc"
    assert offered(reference, "2.3.9-fix 2.4 1.9 2", "upto 2.3") == "2.3.9-fix 2 1.9"
    assert offered(reference, "2.3.1 2.3.0.7 2.3", "upto 2.3.0") == "2.3.0.7 2.3"
    assert offered(reference, "1.5 1.5.0 1.5-fix 1.5.1", "not 1.5") == "1.5.1 1.5-fix"


@REFERENCES
def test_what_is_on_offer(reference):
    assert offered(reference, "1.1-rc 1.2-beta 1.2-rc 1.3-rc", "from 1.2.0-beta2") == "1.2-rc"
    assert offered(reference, "1.1! 1.1.0! 1.2!", current="1.1") == "1.1 1.1.0"
    assert offered(reference, "1.1@7 1.2@8 1.3-fix@0 1.4@6") == "1.3-fix 1.2"


@REFERENCES
def test_the_pick(reference):
    versions = "1.0 1.4 2.1 2.3 3.0"
    assert pick(reference, versions) == ("3.0", 5)
    assert pick(reference, versions, current="1.2") == ("1.4", 2)
    assert pick(reference, versions, current="1.5") == ("2.3", 4)
    assert pick(reference, versions, current="3.0.0") == ("3.0", 5)
    assert pick(reference, versions, current="3.0-fix") is None
    assert pick(reference, "1.0 1 1.0.0") == ("1.0.0", 3)


GOOD_DATA = make("1.0 1.1")
ROWS = [{"version": "1.1", "build": 2}, {"version": "1.0", "build": 1}]
GOOD = {"offered": ROWS, "pick": ROWS[0]}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, [], 3, "abc", {}, NESTED, ROWS, GOOD | {"pick": None}, GOOD | {"pick": ROWS[1]}, GOOD | {"pick": "1.1"},
           GOOD | {"extra": 1}, GOOD | {"offered": ROWS[::-1]}, GOOD | {"offered": ROWS[:1]}, GOOD | {"offered": None}]
    bad += [GOOD | {"offered": [ROWS[0], ROWS[1] | change]} for change in (
        {"build": True}, {"build": 1.0}, {"build": "1"}, {"version": "1"}, {"version": 1.0}, {"more": 1}, {"build": 10**5000},
        {"version": NESTED})]
    for output in bad:
        assert check(GOOD_DATA, output)
    nothing = {"offered": [], "pick": None}
    assert check(make(""), nothing) is None and check(make(""), nothing | {"pick": {}})


VERSION = re.compile(r"(0|[1-9]\d{0,2})(\.(0|[1-9]\d{0,2})){0,3}(-(preview|beta|rc|fix)([1-9]\d?)?)?")


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def day(text):
        value = date.fromisoformat(text)
        assert value.isoformat() == text and 2000 <= value.year <= 2099
        return value

    assert set(data) == {"releases", "limits", "current", "today", "wait"}
    assert len(data["releases"]) <= 100 and len(data["limits"]) <= 10
    assert type(data["wait"]) is int and 0 <= data["wait"] <= 365
    assert data["current"] is None or VERSION.fullmatch(data["current"])
    seen = set()
    for release in data["releases"]:
        assert set(release) == {"version", "build", "released", "withdrawn"} and type(release["withdrawn"]) is bool
        assert VERSION.fullmatch(release["version"]) and day(release["released"]) <= day(data["today"])
        assert type(release["build"]) is int and 1 <= release["build"] <= 10000
        seen.add((first._key(release["version"]), release["build"]))
    assert len(seen) == len(data["releases"])
    for limit in data["limits"]:
        assert set(limit) == {"kind", "version"} and limit["kind"] in ("from", "below", "upto", "not")
        assert VERSION.fullmatch(limit["version"]) and not (limit["kind"] == "upto" and "-" in limit["version"])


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

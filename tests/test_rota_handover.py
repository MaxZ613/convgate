import copy
import json
import random
from datetime import datetime, timedelta

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "rota_handover"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

MOVE = "            queue.remove(chosen)\n            queue.append(chosen)\n"
VOID = "if (rota[a] is None or free(rota[a], b)) and (rota[b] is None or free(rota[b], a)):"
SWAPS = '    for one, other in data["swaps"]:\n'
COUNTED = "points[who] += -(-_counted_minutes(s, e) // 60)"
RANKING = "sorted(people, key=lambda person: -points[person])"
# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "queue: a fixed rotation, whoever is passed over loses the turn": [
        (MOVE, "            at = queue.index(chosen) + 1\n            queue = queue[at:] + queue[:at]\n")],
    "days off: only the first day of the turn": [("        while day < end:\n", "        while day <= start:\n")],
    "days off: the day of the handover at the end not looked at": [
        ("        while day < end:\n", "        while day < end.replace(hour=0, minute=0):\n")],
    "days off: a handover at 00:00 touches the next day": [
        ("        while day < end:\n", "        while day <= end:\n")],
    "days off: ignored in planning": [("person != before and free(person, turn)", "person != before")],
    "two turns in a row: allowed": [("person != before and free(person, turn)", "free(person, turn)")],
    "two turns in a row: also not after a vacant turn": [
        ("before = rota[-1] if rota else None", "before = next((p for p in reversed(rota) if p is not None), None)")],
    "nobody can: the front of the queue takes it": [("and free(person, turn)), None)", "and free(person, turn)), queue[0])")],
    "swaps: days off ignored": [(VOID, "if True:")],
    "swaps: the half that is possible is carried out": [
        (VOID + "\n            rota[a], rota[b] = rota[b], rota[a]",
         "rota[a], rota[b] = (rota[b] if rota[b] is None or free(rota[b], a) else rota[a]), "
         "(rota[a] if rota[a] is None or free(rota[a], b) else rota[b])")],
    "swaps: void if somebody gets two turns in a row": [
        ("            rota[a], rota[b] = rota[b], rota[a]\n",
         "            old = list(rota)\n            rota[a], rota[b] = rota[b], rota[a]\n"
         "            if any(x == y != None for i in (a, b) for x, y in zip(rota[max(i - 1, 0):i + 2], rota[max(i, 1):i + 2])"
         " if i):\n                rota = old\n")],
    "swaps: last one first": [(SWAPS, '    for one, other in reversed(data["swaps"]):\n')],
    "swaps: those of the planned rota": [
        (SWAPS, "    planned = list(rota)\n" + SWAPS),
        (VOID, "if (planned[a] is None or free(planned[a], b)) and (planned[b] is None or free(planned[b], a)):"),
        ("rota[a], rota[b] = rota[b], rota[a]", "rota[a], rota[b] = planned[b], planned[a]")],
    "swaps: not with a vacant turn": [("        a, b = one - 1, other - 1\n",
                                       "        a, b = one - 1, other - 1\n        if None in (rota[a], rota[b]):\n            continue\n")],
    "covers: the earlier in the list holds": [('for cover in data["covers"]:', 'for cover in reversed(data["covers"]):')],
    "covers: the one that starts later holds": [
        ('for cover in data["covers"]:', 'for cover in sorted(data["covers"], key=lambda cover: cover["start"]):')],
    "covers: not over a vacant turn": [
        ('(a, b, cover["person"]), *right]',
         '*[(max(s, a), min(e, b), who and cover["person"]) for s, e, who in duty if s < b and e > a], *right]')],
    "covers: not on a day off": [
        ("        left = [", '        midnights = [datetime.fromisoformat(day) for who, day in days_off if who == cover["person"]]\n'
                            "        if any(a < midnight + DAY and midnight < b for midnight in midnights):\n"
                            "            continue\n        left = [")],
    "stretches: end at every change": [("if stretches and stretches[-1][2] == who:", "if False:")],
    "stretches: vacant ones left out": [
        ('for s, e, who in stretches],', "for s, e, who in stretches if who is not None],")],
    "points: from the whole stretch, not the reported part": [
        ("    stretches = []\n",
         "    runs = []\n    for s, e, who in duty:\n        if s < e and runs and runs[-1][2] == who and runs[-1][1] == s:\n"
         "            runs[-1][1] = e\n        elif s < e:\n            runs.append([s, e, who])\n    stretches = []\n"),
        ("for s, e, who in stretches:\n", "for s, e, who in [r for r in runs if r[0] < end and r[1] > start]:\n")],
    "points: weekend counted once": [("(2 if start.weekday() >= 5 else 1)", "1")],
    "points: weekend by the start of the stretch": [
        (COUNTED, "points[who] += -(-((e - s) // timedelta(minutes=1) * (2 if s.weekday() >= 5 else 1)) // 60)")],
    "points: weekend from Friday's handover on": [
        ("    total = 0\n", "    total = 0\n    shift = CLOCK\n    start, end = start - shift, end - shift\n"),
        ("    length = data", '    global CLOCK\n    CLOCK = first - first.replace(hour=0, minute=0)\n    length = data')],
    "points: rounded down": [(COUNTED, "points[who] += _counted_minutes(s, e) // 60")],
    "points: rounded once per person": [
        (COUNTED, "points[who] += _counted_minutes(s, e)"),
        (f"    ranking = {RANKING}", f"    points = {{who: -(-n // 60) for who, n in points.items()}}\n    ranking = {RANKING}")],
    "points: rounded before the weekend is doubled": [
        (COUNTED, "plain = (e - s) // timedelta(minutes=1)\n"
                  "            points[who] += -(-plain // 60) + -(-(_counted_minutes(s, e) - plain) // 60)")],
    "points: people with 0 left out": [(f"ranking = {RANKING}", f"ranking = [p for p in {RANKING} if points[p]]")],
    "points: equal ones by name": [("key=lambda person: -points[person]", "key=lambda person: (-points[person], person)")],
}

# Cases where two rules affect each other: {the case in words: the two swaps that must both change the answer}
PAIRS = {
    "days off and the queue": ("days off: ignored in planning", "queue: a fixed rotation, whoever is passed over loses the turn"),
    "days off and handovers inside a day, in swaps": (
        "days off: the day of the handover at the end not looked at", "swaps: days off ignored"),
    "vacant turns and swaps": ("nobody can: the front of the queue takes it", "swaps: not with a vacant turn"),
    "merged stretches and rounding": ("stretches: end at every change", "points: rounded once per person"),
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


def make(turns=4, people="abc", handover="00:00", off=(), swaps=(), covers=(), report=None, turn_days=1):
    """Starts on Monday, 4 March 2024. Moments are ("DD", "HH:MM") pairs in that month."""
    def period(a, b):
        return {"start": f"2024-03-{a}", "end": f"2024-03-{b}"}

    end = f"{4 + turns * turn_days:02}T{handover}"
    return {
        "people": list(people), "first_day": "2024-03-04", "handover": handover, "turn_days": turn_days, "turns": turns,
        "days_off": [{"person": person, "date": f"2024-03-{day:02}"} for person, day in off],
        "swaps": [list(swap) for swap in swaps],
        "covers": [{"person": person} | period(a, b) for person, a, b in covers],
        "report": period(*(report or (f"04T{handover}", end))),
    }


def rota(reference, **fields):
    """Who is on call at the start of each day, - for nobody, with turns of a day."""
    data = make(**fields)
    rows = reference(data)["stretches"]
    start = datetime.fromisoformat(data["report"]["start"])
    days = [(start + timedelta(days=n)).isoformat(timespec="minutes") for n in range(data["turns"])]
    return "".join(next(row["person"] or "-" for row in rows if row["start"] <= day < row["end"]) for day in days)


def points(reference, **fields):
    return {row["person"]: row["points"] for row in reference(make(**fields))["points"]}


@REFERENCES
def test_planning(reference):
    assert rota(reference, turns=7) == "abcabca"
    assert rota(reference, turns=7, off=[("a", 4)]) == "bacbacb"  # a stays at the front
    assert rota(reference, turns=5, off=[("b", 5), ("c", 5)]) == "a-bca"
    assert rota(reference, turns=4, people="ab", off=[("b", 5), ("b", 6)]) == "a-ab"
    assert rota(reference, turns=3, off=[("a", 5)]) == "abc"
    assert rota(reference, turns=3, off=[("a", 5)], handover="00:01") == "bca"


@REFERENCES
def test_swaps(reference):
    assert rota(reference, swaps=[(1, 2)]) == "baca"
    assert rota(reference, swaps=[(1, 2), (2, 3)]) == "bcaa"
    assert rota(reference, swaps=[(1, 2), (1, 3)], off=[("a", 5)]) == "cbaa"
    assert rota(reference, turns=5, off=[("b", 5), ("c", 5)], swaps=[(1, 2)]) == "-abca"
    assert rota(reference, turns=5, off=[("b", 5), ("c", 5)], swaps=[(2, 3)]) == "a-bca"


@REFERENCES
def test_covers_and_stretches(reference):
    data = make(turns=3, covers=[("c", "04T10:00", "05T08:00"), ("b", "04T20:00", "05T01:00"), ("a", "01T00:00", "04T02:00")],
                report=("04T01:00", "06T12:00"))
    assert [(row["start"][-8:], row["person"]) for row in reference(data)["stretches"]] == [
        ("04T01:00", "a"), ("04T10:00", "c"), ("04T20:00", "b"), ("05T01:00", "c"), ("05T08:00", "b"), ("06T00:00", "c")]
    assert reference(data)["stretches"][-1]["end"] == "2024-03-06T12:00"


@REFERENCES
def test_points(reference):
    assert points(reference, turns=1, report=("04T00:00", "04T02:01")) == {"a": 3, "b": 0, "c": 0}
    # a: 90 minutes, then 90 more after a cover of an hour
    assert points(reference, turns=1, report=("04T00:00", "04T04:00"), covers=[("b", "04T01:30", "04T02:30")]) == {
        "a": 4, "b": 1, "c": 0}
    # b has the turn from Friday 09:00 to Saturday 09:00: 15 hours and twice 9
    assert points(reference, turns=5, handover="09:00", report=("08T09:00", "09T09:00")) == {"b": 33, "a": 0, "c": 0}
    assert points(reference, turns=6, people="ab", report=("09T00:00", "09T00:20")) == {"a": 0, "b": 1}
    assert [row["person"] for row in reference(make(turns=3, people="zma"))["points"]] == ["z", "m", "a"]


GOOD_DATA = make(turns=1, people="ab", report=("04T00:00", "04T02:00"))
GOOD = {"stretches": [{"start": "2024-03-04T00:00", "end": "2024-03-04T02:00", "person": "a"}],
        "points": [{"person": "a", "points": 2}, {"person": "b", "points": 0}]}
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    row, best = GOOD["stretches"][0], GOOD["points"][0]
    bad = [None, [], 3, "abc", {}, NESTED, GOOD["points"], GOOD | {"extra": 1}, GOOD | {"points": GOOD["points"][:1]},
           GOOD | {"points": GOOD["points"][::-1]}, GOOD | {"points": None}, GOOD | {"stretches": []}]
    bad += [GOOD | {"stretches": [row | change]} for change in (
        {"person": None}, {"person": "b"}, {"start": "2024-03-04T00:00:00"}, {"end": NESTED}, {"more": 1})]
    bad += [GOOD | {"points": [best | {"points": value}, GOOD["points"][1]]} for value in (2.0, "2", None, True, 10**5000)]
    bad += [GOOD | {"points": [best, {"person": "b", "points": False}]}]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    def moment(text):
        time = datetime.fromisoformat(text)
        assert time.isoformat(timespec="minutes") == text and 2000 <= time.year <= 2099
        return time

    assert set(data) == {"people", "first_day", "handover", "turn_days", "turns", "days_off", "swaps", "covers", "report"}
    people = data["people"]
    assert 2 <= len(set(people)) == len(people) <= 12
    assert all(1 <= len(name) <= 12 and name.isalpha() and name.islower() for name in people)
    assert 1 <= data["turns"] <= 60 and 1 <= data["turn_days"] <= 14
    first_start = moment(f"{data['first_day']}T{data['handover']}")
    off = [(entry["person"], entry["date"]) for entry in data["days_off"]]
    assert len(set(off)) == len(off) <= 200 and all(person in people for person, _ in off)
    for _, day in off:
        moment(f"{day}T00:00")
    assert len(data["swaps"]) <= 20 and len(data["covers"]) <= 20
    assert all(len(set(swap)) == len(swap) == 2 and 1 <= min(swap) and max(swap) <= data["turns"] for swap in data["swaps"])
    for cover in data["covers"]:
        assert set(cover) == {"person", "start", "end"} and cover["person"] in people
        assert moment(cover["start"]) < moment(cover["end"])
    start, end = moment(data["report"]["start"]), moment(data["report"]["end"])
    assert first_start <= start < end <= first_start + timedelta(days=data["turns"] * data["turn_days"])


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
    met = sum(one(data) != answer != other(data) for data, answer in zip(truth.inputs, right))
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

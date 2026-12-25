import copy
import json
import random
from collections import Counter
from datetime import date

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "season_table"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

SHARE = 'points = sum(data["points"][place - 1 : place - 1 + tied[place]]) // tied[place]'
HALF = "points = (points + 1) // 2"
ORDER = "key=lambda r: r[:2], reverse=True"
KEY = 'key = (-row["points"], -firsts, -sum(points for points, _, _ in results))'
RANK = 'row["rank"] = keys.index(key) + 1'
# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "tied places: all get the full points": [(SHARE, 'points = sum(data["points"][place - 1 : place])')],
    "tied places: rounded up": [(SHARE, SHARE.replace("= sum", "= -(-sum") + ")")],
    "tied places: only listed places shared": [
        (SHARE, SHARE.replace("// tied[place]", '// max(1, min(tied[place], len(data["points"]) - place + 1))'))],
    "early season: full points": [(HALF, "pass")],
    "early season: rounded down": [(HALF, "points = points // 2")],
    "early season: halved before the tie is shared out": [
        (SHARE, 'points = sum(data["points"][place - 1 : place - 1 + tied[place]]) / tied[place]'),
        (HALF, "points = -int(-points // 2)"),
        ("            players.setdefault", "            points = int(points)\n            players.setdefault")],
    "cut-off day: not early": [('event["day"] <= data["half_until"]', 'event["day"] < data["half_until"]')],
    "best: all results count": [("room = max(0, ", "room = max(99, ")],
    "equal results: the earlier day counts": [
        (ORDER, "key=lambda r: r[1]"),
        ("        room = ", "        others.sort(key=lambda r: -r[0])\n        room = ")],
    "disqualified: can be dropped": [
        ("[result for result in results if result[2] is None]", "[]"),
        ("(result for result in results if result[2] is not None)", "results")],
    "disqualified: uses up nothing": [('data["best"] - len(disqualified)', 'data["best"]')],
    "disqualified: not a start": [
        ('"starts": len(results)', '"starts": len(others)'),
        ('len(results) < data["min_starts"]', 'len(others) < data["min_starts"]')],
    "min_starts: ignored": [('len(results) < data["min_starts"]', "False")],
    "min_starts: exactly that many is too few": [
        ('len(results) < data["min_starts"]', 'len(results) <= data["min_starts"]')],
    "first places: not compared": [(KEY, KEY.replace("-firsts, ", ""))],
    "first places: dropped ones too": [("for _, _, place in counting", "for _, _, place in results")],
    "all points: not compared": [(KEY, KEY.replace(", -sum(points for points, _, _ in results)", ""))],
    "all points before first places": [
        (KEY, 'key = (-row["points"], -sum(points for points, _, _ in results), -firsts)')],
    "shared rank: 1, 2, 2, 3": [(RANK, 'row["rank"] = sorted(set(keys)).index(key) + 1')],
    "shared rank: none": [
        ("    for key, _, row in ranked:\n        " + RANK,
         '    for place, (_, _, row) in enumerate(ranked):\n        row["rank"] = place + 1')],
    "shared rank: names in input order": [("key=lambda entry: entry[:2]", "key=lambda entry: entry[0]")],
    "unranked: by points": [
        ('sorted(unranked, key=lambda row: row["player"])',
         'sorted(unranked, key=lambda row: (-row["points"], row["player"]))')],
}


# Pairs that affect each other: with the first rule turned to its habit, the ranks change through the second one.
PAIRS = {
    "which of two equal results counts, and first places": "equal results: the earlier day counts",
    "a disqualification as a start, and min_starts": "disqualified: not a start",
    "a disqualification among the results that count, and season points": "disqualified: uses up nothing",
    "rounding a shared place and then halving it, and season points": "early season: halved before the tie is shared out",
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


def make(events, points=(10, 6, 4), best=2, half_until="2000-01-01", min_starts=0):
    """`events` is {day of May 2024: {player: place}}."""
    return {
        "events": [{"day": f"2024-05-{day:02}", "results": [{"player": p, "place": place} for p, place in found.items()]}
                   for day, found in events.items()],
        "points": list(points), "best": best, "half_until": half_until, "min_starts": min_starts,
    }


def points(reference, *args, **fields):
    return {row["player"]: row["points"] for row in reference(make(*args, **fields))}


def ranks(reference, *args, **fields):
    return [(row["rank"], row["player"]) for row in reference(make(*args, **fields))]


@REFERENCES
def test_points_for_ties_and_the_early_season(reference):
    event = {"a": 1, "b": 1, "c": 3, "d": 3, "e": 3, "f": 6}
    assert points(reference, {2: event}, [10, 5, 4, 1]) == {"a": 7, "b": 7, "c": 1, "d": 1, "e": 1, "f": 0}
    assert points(reference, {2: event}, [10, 5, 4, 1], half_until="2024-05-02")["a"] == 4
    assert points(reference, {2: event}, [10, 5, 4, 1], half_until="2024-05-01")["a"] == 7
    assert points(reference, {2: {"a": 1, "b": 1}}, [4, 3], half_until="2024-05-02")["a"] == 2  # 3.5 to 3, then 1.5 to 2


@REFERENCES
def test_which_results_count(reference):
    def dropped(events, **fields):
        row = next(row for row in reference(make(events, **fields)) if row["player"] == "a")
        return row["points"], [int(day[-2:]) for day in row["dropped"]]

    assert dropped({3: {"a": 1}, 1: {"a": 1}, 2: {"a": 1}}) == (20, [1])
    assert dropped({3: {"a": None}, 1: {"a": 1}, 2: {"a": 1}}) == (10, [1])
    assert dropped({3: {"a": None}, 1: {"a": 1}, 2: {"a": None}, 4: {"a": None}}) == (0, [1])


@REFERENCES
def test_the_order_of_the_table(reference):
    # Both have 10 points; b has the win. Then: equal wins, and only a's dropped result separates them.
    assert ranks(reference, {1: {"a": 2, "b": 1}, 2: {"a": 2, "b": 3}}, [10, 5, 0]) == [(1, "b"), (2, "a")]
    assert ranks(reference, {1: {"a": 1, "b": 2}, 2: {"b": 1, "a": 3}}, best=1) == [(1, "b"), (2, "a")]
    assert ranks(reference, {1: {"d": 1, "c": 2, "b": 2, "a": 4}}) == [(1, "d"), (2, "b"), (2, "c"), (4, "a")]
    season = {1: {"z": 1, "c": 2, "b": 3}, 2: {"b": 1, "x": None}, 3: {"x": 1}}
    assert ranks(reference, season, min_starts=2) == [(1, "b"), (2, "x"), (None, "c"), (None, "z")]
    assert reference(make({})) == reference(make({1: {}})) == []


GOOD_DATA = make({1: {"a": 1, "b": 2}, 2: {"a": 1}}, best=1, min_starts=2)
GOOD = [{"rank": 1, "player": "a", "points": 10, "starts": 2, "dropped": ["2024-05-01"]},
        {"rank": None, "player": "b", "points": 6, "starts": 1, "dropped": []}]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, {}, 3, "abc", [], NESTED, GOOD[:1], GOOD[::-1], GOOD + [GOOD[1]], [GOOD[0], None]]
    bad += [[GOOD[0] | change, GOOD[1]] for change in (
        {"rank": True}, {"rank": None}, {"rank": 1.0}, {"points": 10.0}, {"points": "10"}, {"points": 10**5000},
        {"starts": 1}, {"dropped": []}, {"dropped": None}, {"dropped": NESTED}, {"player": "b"}, {"extra": 1})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    assert set(data) == {"events", "points", "best", "half_until", "min_starts"}
    assert 1 <= len(data["points"]) <= 30 and data["points"] == sorted(data["points"], reverse=True)
    assert all(type(p) is int and 0 <= p <= 1000 for p in data["points"])
    assert 1 <= data["best"] <= 30 and 0 <= data["min_starts"] <= 30
    days = [event["day"] for event in data["events"]]
    assert len(days) == len(set(days)) <= 30
    assert all(2000 <= date.fromisoformat(day).year <= 2099 for day in [*days, data["half_until"]])
    for event in data["events"]:
        names = [result["player"] for result in event["results"]]
        assert len(names) == len(set(names)) <= 30
        assert all(name.isascii() and name.isalpha() and name.islower() and len(name) <= 12 for name in names)
        places = Counter(result["place"] for result in event["results"] if result["place"] is not None)
        taken = 0
        for place in sorted(places):
            assert place == taken + 1
            taken += places[place]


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
def test_every_pair_of_rules_changes_ranks_in_at_least_60_truth_inputs(truth, pair):
    changed = without(RULES[PAIRS[pair]])

    def places(reference, data):
        return [(row["rank"], row["player"]) for row in reference(data)]

    decided = sum(places(changed, data) != places(first.reference, data) for data in truth.inputs)
    print(f"{pair}: {decided} of {len(truth.inputs)}")
    assert decided >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

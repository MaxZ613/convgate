import copy
import json
import random

import pytest

from convgate.graders import grade
from convgate.task import TASKS, Task, load_module
from convgate.truth import Truth

FOLDER = TASKS / "rating_update"
first = load_module(FOLDER / "check.py")
second = load_module(FOLDER / "truth" / "second_reference.py")

CHECKS = pytest.mark.parametrize("check", [first.check, second.check], ids=["first", "second"])
REFERENCES = pytest.mark.parametrize("reference", [first.reference, second.reference], ids=["first", "second"])

SUM = "sums[name] += 500 * sign - gap"
DECAY = 'player["rating"] = min(player["rating"], max(data["floor"], player["rating"] - data["decay"]))'
UNRATED = 'start[game["a"]] is None and start[game["b"]] is None'
FIRST = 'player["rating"] = player["peak"] = sum(worth) // len(worth)'

# {rule, and the habit that replaces it: [(text in check.py, its replacement), ...]}
RULES = {
    "ratings: updated after every game": [
        ("gap = max(-400, min(400, start[name] - start[other]))",
         'live = {n: start[n] + _rounded(sums[n] * _factor(data, players[n])) for n in (name, other)}\n'
         "                    gap = max(-400, min(400, live[name] - live[other]))")],
    "difference: no limit of 400": [
        ("gap = max(-400, min(400, start[name] - start[other]))", "gap = start[name] - start[other]")],
    "difference: limited in one direction only": [
        ("gap = max(-400, min(400, start[name] - start[other]))", "gap = min(400, start[name] - start[other])")],
    "rounding: per game": [
        (SUM, "sums[name] += 1000 * _rounded((500 * sign - gap) * _factor(data, players[name])) "
              "/ _factor(data, players[name])"),
        ("size = (abs(points) + 500) // 1000", "size = int((abs(points) + 500.001) // 1000)")],
    "rounding: half to even": [("size = (abs(points) + 500) // 1000", "size = round(abs(points) / 1000)")],
    "rounding: half up": [("return size if points >= 0 else -size", "return (points + 500) // 1000")],
    "factor: a top player by the present rating": [('player["peak"] >= data["top"]', 'player["rating"] >= data["top"]')],
    "factor: exactly top is not a top player": [('player["peak"] >= data["top"]', 'player["peak"] > data["top"]')],
    "factor: new goes before top": [
        ('player["peak"] >= data["top"]', 'player["peak"] >= data["top"] and player["games"] >= data["new_until"]')],
    "factor: still new at exactly new_until": [
        ('player["games"] < data["new_until"]', 'player["games"] <= data["new_until"]')],
    "factor: with the games of the period added": [
        ('            player["rating"] += _rounded(sums[name] * _factor(data, player))\n'
         '            player["games"] += counts[name]\n',
         '            player["games"] += counts[name]\n'
         '            player["rating"] += _rounded(sums[name] * _factor(data, player))\n')],
    "opponents without a rating: added to games": [
        ("                elif start[other] is not None:",
         "                elif start[other] is None:\n                    counts[name] += 1\n                else:")],
    "pair limit: none": [('if met[pair] <= data["pair_limit"]', "if True")],
    "pair limit: forfeits use it up": [
        (f'if game["forfeit"] or ({UNRATED}):', f"if {UNRATED}:"),
        ('if met[pair] <= data["pair_limit"]', 'if met[pair] <= data["pair_limit"] and not game["forfeit"]')],
    "pair limit: over all periods": [
        ("    met = {}\n", '    met = data.setdefault("met", {}) if start else {}\n'),
        ("def reference(data):\n", "def reference(data):\n    data = dict(data)\n")],
    "forfeits: rated": [(f'if game["forfeit"] or ({UNRATED}):', f"if {UNRATED}:")],
    "forfeits: nobody takes part": [('{game["winner"]} if game["forfeit"]', 'set() if game["forfeit"]')],
    "forfeits: both take part": [
        ('{game["winner"]} if game["forfeit"] else {game["a"], game["b"]}', '{game["a"], game["b"]}')],
    "taking part: only against an opponent with a rating": [
        ('else {game["a"], game["b"]}', 'else {n for n in (game["a"], game["b"]) if None not in (start[game["a"]], start[game["b"]])}')],
    "first rating: only games of one period": [
        ("        start = {name", '        for player in players.values():\n            player["worth"] = []\n        start = {name')],
    "first rating: more than min_games needed": [('len(worth) >= data["min_games"]', 'len(worth) > data["min_games"]')],
    "first rating: rounded to the nearest": [(FIRST, FIRST.replace("sum(worth) //", "(2 * sum(worth) + len(worth)) // 2 //"))],
    "first rating: games start at 0": [('player["games"] = len(worth)', 'player["games"] = 0')],
    "breaks: decay from period `grace` on": [('player["away"] > data["grace"]', 'player["away"] >= data["grace"]')],
    "breaks: decay once per break": [('player["away"] > data["grace"]', 'player["away"] == data["grace"] + 1')],
    "breaks: not in a row": [('player["away"] = 0 if name in present else', 'player["away"] = player["away"] if name in present else')],
    "breaks: no floor": [(DECAY, 'player["rating"] -= data["decay"]')],
    "breaks: a rating below the floor is lifted": [(DECAY, 'player["rating"] = max(data["floor"], player["rating"] - data["decay"])')],
    "peak: never raised": [('            player["peak"] = max(player["peak"], player["rating"])\n', "")],
    "order: most games first": [('-row["rating"], row["games"]', '-row["rating"], -row["games"]')],
    "order: games ignored": [('-row["rating"], row["games"], row["name"]', '-row["rating"], row["name"]')],
}


def _states(data):
    """The reference's players after every number of periods."""
    for n in range(len(data["periods"]) + 1):
        yield {row["name"]: row for row in first.reference(data | {"periods": data["periods"][:n]})}


def _first_rating_then_play(data):
    states = list(_states(data))
    unrated = [name for name, row in states[0].items() if row["rating"] is None]
    return any(a[name]["rating"] is not None and b[name]["games"] > a[name]["games"]
               for a, b in zip(states, states[1:]) for name in unrated)


def _limit_delays_a_first_rating(data):
    unrated = {player["name"] for player in data["players"] if player["rating"] is None}
    free = {row["name"]: row["rating"] for row in first.reference(data | {"pair_limit": 20})}
    return any(row["name"] in unrated and row["rating"] is None is not free[row["name"]] for row in first.reference(data))


def _top_and_new(data):
    states = list(_states(data))
    return any(row["rating"] is not None and row["peak"] >= data["top"] and row["games"] < data["new_until"]
               and b[name]["games"] > row["games"]
               for a, b in zip(states, states[1:]) for name, row in a.items())


# Cases where two rules affect each other: {the case in words: does an input hold it?}
PAIRS = {
    "a player with a fresh rating plays rated games": _first_rating_then_play,
    "a player is both new and a top player": _top_and_new,
    "the pair limit keeps a player from a first rating": _limit_delays_a_first_rating,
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


def make(players, *periods, **fields):
    """Players are name=(rating, games, peak). A game is "a>b" (a won), "a=b" (a draw) or "a!b" (b didn't turn up)."""
    rows = [{"name": name, "rating": rating, "peak": rating if peak is None else peak, "games": games}
            for name, (rating, games, peak) in players.items()]
    played = [[{"a": g[0], "b": g[2], "winner": None if g[1] == "=" else g[0], "forfeit": g[1] == "!"} for g in games.split()]
              for games in periods]
    return {"players": rows, "periods": played, "min_games": 2, "pair_limit": 2, "new_until": 10, "top": 2000,
            "grace": 1, "decay": 30, "floor": 1000} | fields


def ratings(reference, players, *periods, **fields):
    rows = reference(make({n: (*p, None, None)[:3] for n, p in players.items()}, *periods, **fields))
    return {row["name"]: (row["rating"], row["games"]) for row in rows}


@REFERENCES
def test_the_change_and_its_rounding(reference):
    def after(a, b, games):
        return tuple(r for r, _ in ratings(reference, {"a": a, "b": b}, games, pair_limit=9).values())

    assert sorted(after((1500, 20), (1500, 5), "a>b")) == [1480, 1510]
    assert sorted(after((1525, 20), (1500, 20), "a=b")) == [1501, 1524]  # half a point each way
    assert sorted(after((1500, 20), (2000, 20), "a>b a>b")) == [1536, 1982]  # 10 for b, whose peak is the top


@REFERENCES
def test_a_period_uses_the_ratings_at_its_start(reference):
    players = {"a": (1500, 20), "b": (1500, 20), "c": (1500, 20)}
    assert ratings(reference, players, "a>b b>c") == {"a": (1510, 21), "b": (1500, 22), "c": (1490, 21)}
    assert ratings(reference, players, "a>b a>b a>b") == {"a": (1520, 22), "c": (1500, 20), "b": (1480, 22)}


@REFERENCES
def test_first_ratings(reference):
    players = {"a": (1500, 20), "b": (1601, 20), "u": (None, 0)}
    assert ratings(reference, players, "u>a u!b")["u"] == (None, 1)
    assert ratings(reference, players, "u>a", "u=b")["u"] == (1750, 2)
    assert ratings(reference, players, "u>a", "u=b")["b"] == (1601, 20)
    assert ratings(reference, players | {"v": (None, 0)}, "u>v u>v")["u"] == (None, 0)
    low = {"a": (0, 20), "b": (1, 20), "u": (None, 0)}
    assert ratings(reference, low, "a>u b=u")["u"] == (-200, 2)


@REFERENCES
def test_periods_without_play(reference):
    players = {"a": (1100, 20), "b": (900, 20), "c": (1500, 20)}

    def a(*periods, **fields):
        return ratings(reference, players, *periods, **fields)["a"][0]

    assert [a(*[""] * n) for n in range(6)] == [1100, 1100, 1070, 1040, 1010, 1000]
    assert ratings(reference, players, *[""] * 5)["b"][0] == 900
    assert a("", "a!c", "", "") == 1070 and a("", "c!a", "") == 1040


GOOD_DATA = make({"a": (1500, 3, None), "b": (1600, 3, None), "c": (None, 0, None)})
GOOD = [{"name": "b", "rating": 1600, "peak": 1600, "games": 3}, {"name": "a", "rating": 1500, "peak": 1500, "games": 3},
        {"name": "c", "rating": None, "peak": None, "games": 0}]
NESTED = []
for _ in range(20_000):
    NESTED = [NESTED]


@CHECKS
def test_only_the_exact_answer_passes(check):
    assert check(GOOD_DATA, GOOD) is None
    bad = [None, {}, 3, "abc", [], NESTED, GOOD[:2], GOOD[::-1], GOOD * 2, [None, *GOOD[1:]]]
    bad += [[GOOD[0] | change, *GOOD[1:]] for change in (
        {"rating": 1600.0}, {"rating": "1600"}, {"rating": None}, {"rating": 10**5000}, {"peak": NESTED}, {"games": True},
        {"name": "a"}, {"more": 1})]
    for output in bad:
        assert check(GOOD_DATA, output)


def assert_valid(data):
    """Everything spec.md promises about an input."""
    settings = {"min_games": (1, 20), "pair_limit": (1, 20), "new_until": (0, 100), "top": (0, 4000), "grace": (0, 24),
                "decay": (0, 200), "floor": (0, 4000)}
    assert set(data) == {"players", "periods", *settings}
    assert all(type(data[key]) is int and low <= data[key] <= high for key, (low, high) in settings.items())
    names = {player["name"] for player in data["players"]}
    assert 1 <= len(data["players"]) == len(names) <= 40
    assert all(1 <= len(n) <= 12 and n.isascii() and n.isalpha() and n.islower() for n in names)
    for p in data["players"]:
        assert set(p) == {"name", "rating", "peak", "games"} and type(p["games"]) is int and 0 <= p["games"] <= 10_000
        if p["rating"] is None:
            assert p["peak"] is None and p["games"] == 0
        else:
            assert type(p["rating"]) is type(p["peak"]) is int and 0 <= p["rating"] <= p["peak"] <= 4000
    assert len(data["periods"]) <= 24
    for games in data["periods"]:
        assert len(games) <= 100
        for g in games:
            assert set(g) == {"a", "b", "winner", "forfeit"} and g["a"] != g["b"] and {g["a"], g["b"]} <= names
            assert type(g["forfeit"]) is bool and g["winner"] in (g["a"], g["b"], *[None] * (not g["forfeit"]))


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
    met = sum(bool(PAIRS[pair](data)) for data in truth.inputs)
    print(f"{pair}: {met} of {len(truth.inputs)}")
    assert met >= 60


def test_the_right_solution_passes_truth_and_the_graders(truth):
    paths = {name: path for name, path in Task(FOLDER).solutions().items() if name.startswith("correct/")}
    assert paths
    for path in paths.values():
        assert truth.failures(path) == ([], 0)
        assert grade(Task(FOLDER), path) == {"naive": None, "more examples": None}

"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Nothing is updated in place: a player's state after period n is worked out from the definitions and the states before.
"""
import json
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from math import floor


def _score(game, name):
    return 500 if game["winner"] is None else 1000 if game["winner"] == name else 0


def _opponent(game, name):
    return game["b"] if game["a"] == name else game["a"]


def _counted(data, games, before, name):
    """The rated games of `name` in a period; `before` is everyone's (rating, peak, games) at its start."""
    own = [g for g in games if name in (g["a"], g["b"]) and not g["forfeit"]
           and (before[g["a"]][0] is not None or before[g["b"]][0] is not None)]
    return [g for i, g in enumerate(own)
            if sum(_opponent(h, name) == _opponent(g, name) for h in own[:i]) < data["pair_limit"]]


def _takes_part(games, name):
    return any(name == g["winner"] or (not g["forfeit"] and name in (g["a"], g["b"])) for g in games)


def _after(data, history, n, name):
    """(rating, peak, games) of `name` after period n; history[i] holds everyone's before period i."""
    before = history[n]
    rating, peak, count = before[name]
    if rating is None:
        worth = [history[i][_opponent(g, name)][0] + Fraction(4, 5) * (_score(g, name) - 500)
                 for i in range(n + 1) for g in _counted(data, data["periods"][i], history[i], name)]
        if len(worth) < data["min_games"]:
            return None, None, len(worth)
        first = floor(Fraction(sum(worth), len(worth)))
        return first, first, len(worth)

    games = [g for g in _counted(data, data["periods"][n], before, name) if before[_opponent(g, name)][0] is not None]
    surplus = 0
    for g in games:
        difference = rating - before[_opponent(g, name)][0]
        if abs(difference) > 400:
            difference = 400 if difference > 0 else -400
        surplus += _score(g, name) - (500 + difference)
    factor = 10 if peak >= data["top"] else 40 if count < data["new_until"] else 20
    new = rating + int((Decimal(surplus * factor) / 1000).quantize(Decimal(1), ROUND_HALF_UP))

    row = 0  # periods without play up to and with this one
    while row <= n and history[n - row][name][0] is not None and not _takes_part(data["periods"][n - row], name):
        row += 1
    if row > data["grace"] and new > data["floor"]:
        new = max(new - data["decay"], data["floor"])
    return new, max(peak, new), count + len(games)


def reference(data):
    history = [{p["name"]: (p["rating"], p["peak"], p["games"]) for p in data["players"]}]
    for n in range(len(data["periods"])):
        history.append({name: _after(data, history, n, name) for name in history[0]})
    rows = [{"name": name, "rating": r, "peak": p, "games": g} for name, (r, p, g) in sorted(history[-1].items())]
    rows.sort(key=lambda row: 0 if row["rating"] is None else row["games"])
    rows.sort(key=lambda row: (row["rating"] is None, -(row["rating"] or 0)))
    return rows


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"

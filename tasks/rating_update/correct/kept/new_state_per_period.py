"""A pure step from one period's states to the next: each player looks through the rated games for their own."""

from decimal import ROUND_HALF_UP, Decimal
from functools import reduce
from typing import NamedTuple


class State(NamedTuple):
    rating: int | None
    peak: int | None
    games: int
    collected: tuple = ()
    away: int = 0


def rated_games(period, states, pair_limit):
    kept = []
    for game in period:
        a, b = game["a"], game["b"]
        if game["forfeit"] or (states[a].rating is None and states[b].rating is None):
            continue
        same_pair = sum(1 for earlier in kept if {earlier["a"], earlier["b"]} == {a, b})
        if same_pair < pair_limit:
            kept.append(game)
    return kept


def took_part(name, period):
    for game in period:
        if name in (game["a"], game["b"]) and (not game["forfeit"] or game["winner"] == name):
            return True
    return False


def own_results(name, rated, states):
    """(rating of the opponent, outcome) of the player's rated games, with outcome 1, 0 or -1."""
    results = []
    for game in rated:
        if name == game["a"]:
            opponent = game["b"]
        elif name == game["b"]:
            opponent = game["a"]
        else:
            continue
        if game["winner"] is None:
            outcome = 0
        else:
            outcome = 1 if game["winner"] == name else -1
        results.append((states[opponent].rating, outcome))
    return results


def without_rating(state, results, rules):
    collected = state.collected + tuple(rating + 400 * outcome for rating, outcome in results)
    if len(collected) < rules["min_games"]:
        return state._replace(collected=collected, games=len(collected))
    first = sum(collected) // len(collected)
    return State(first, first, len(collected))


def with_rating(state, results, rules):
    points = Decimal(0)
    played = 0
    for opponent, outcome in results:
        if opponent is None:
            continue
        lead = state.rating - opponent
        if lead > 400:
            lead = 400
        elif lead < -400:
            lead = -400
        score = {1: 1000, 0: 500, -1: 0}[outcome]
        points += score - (500 + lead)
        played += 1
    factor = 10 if state.peak >= rules["top"] else 40 if state.games < rules["new_until"] else 20
    change = int((points * factor / 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    rating = state.rating + change
    return State(rating, max(rating, state.peak), state.games + played)


def absent(state, rules):
    away = state.away + 1
    rating = state.rating
    if away > rules["grace"] and rating > rules["floor"]:
        rating = max(rating - rules["decay"], rules["floor"])
    return state._replace(rating=rating, away=away)


def solve(data):
    def step(states, period):
        rated = rated_games(period, states, data["pair_limit"])
        following = {}
        for name, state in states.items():
            results = own_results(name, rated, states)
            if state.rating is None:
                following[name] = without_rating(state, results, data)
            elif took_part(name, period):
                following[name] = with_rating(state, results, data)
            else:
                following[name] = absent(state, data)
        return following

    begin = {p["name"]: State(p["rating"], p["peak"], p["games"]) for p in data["players"]}
    end = reduce(step, data["periods"], begin)

    def place(name):
        state = end[name]
        if state.rating is None:
            return (1, 0, 0, name)
        return (0, -state.rating, state.games, name)

    return [
        {"name": name, "rating": end[name].rating, "peak": end[name].peak, "games": end[name].games}
        for name in sorted(end, key=place)
    ]

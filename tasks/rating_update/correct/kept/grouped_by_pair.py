"""Players as numbers in parallel lists, games grouped by pair, and the period last played in instead of a counter."""

from fractions import Fraction
from math import floor


def round_away(value):
    return floor(value + Fraction(1, 2)) if value > 0 else -floor(-value + Fraction(1, 2))


def solve(data):
    players = sorted(data["players"], key=lambda player: player["name"])
    number = {player["name"]: i for i, player in enumerate(players)}
    size = len(players)
    ratings = [player["rating"] for player in players]
    peaks = [player["peak"] for player in players]
    games = [player["games"] for player in players]
    collected = [[] for _ in players]
    last_seen = [-1] * size

    for now, period in enumerate(data["periods"]):
        by_pair = {}
        for game in period:
            a, b = number[game["a"]], number[game["b"]]
            win = None if game["winner"] is None else number[game["winner"]]
            if game["forfeit"]:
                last_seen[win] = now
                continue
            last_seen[a] = last_seen[b] = now
            by_pair.setdefault((min(a, b), max(a, b)), []).append(win)

        factors = []
        for i in range(size):
            if ratings[i] is None:
                factors.append(0)
            elif peaks[i] >= data["top"]:
                factors.append(10)
            else:
                factors.append(40 if games[i] < data["new_until"] else 20)

        changes = [Fraction(0)] * size
        for (low, high), winners in by_pair.items():
            winners = winners[: data["pair_limit"]]
            r_low, r_high = ratings[low], ratings[high]
            if r_low is None and r_high is None:
                continue
            if r_low is None or r_high is None:
                new, known = (low, r_high) if r_low is None else (high, r_low)
                for win in winners:
                    collected[new].append(known if win is None else known + 400 if win == new else known - 400)
                continue
            # What one of the two gains before the factor, the other one loses.
            lead = sorted((-400, r_low - r_high, 400))[1]
            points = sum(500 if win is None else 1000 if win == low else 0 for win in winners)
            surplus = points - len(winners) * (500 + lead)
            changes[low] += Fraction(surplus * factors[low], 1000)
            changes[high] -= Fraction(surplus * factors[high], 1000)
            games[low] += len(winners)
            games[high] += len(winners)

        for i in range(size):
            if ratings[i] is None:
                games[i] = len(collected[i])
                if games[i] >= data["min_games"]:
                    ratings[i] = peaks[i] = floor(Fraction(sum(collected[i]), games[i]))
            elif now - last_seen[i] > data["grace"] and last_seen[i] != now:
                if ratings[i] > data["floor"]:
                    ratings[i] = max(ratings[i] - data["decay"], data["floor"])
            else:
                ratings[i] += round_away(changes[i])
                peaks[i] = max(peaks[i], ratings[i])

    # The players are in alphabetical order already, and sorting keeps the order of equals.
    order = [i for i in range(size) if ratings[i] is not None]
    order.sort(key=lambda i: games[i])
    order.sort(key=lambda i: ratings[i], reverse=True)
    order += [i for i in range(size) if ratings[i] is None]
    return [
        {"name": players[i]["name"], "rating": ratings[i], "peak": peaks[i], "games": games[i]} for i in order
    ]

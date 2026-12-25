"""Plain dictionaries and a copy of the ratings at the start of each period; the games are read once per period."""

from collections import Counter, defaultdict


def rounded(numerator, denominator):
    """Nearest whole number, halves away from zero."""
    size = (2 * abs(numerator) + denominator) // (2 * denominator)
    return size if numerator >= 0 else -size


def solve(data):
    names = [player["name"] for player in data["players"]]
    rating = {player["name"]: player["rating"] for player in data["players"]}
    peak = {player["name"]: player["peak"] for player in data["players"]}
    games = {player["name"]: player["games"] for player in data["players"]}
    worth = {name: 0 for name in names}  # total worth of the games collected without a rating
    idle = {name: 0 for name in names}

    for period in data["periods"]:
        start = dict(rating)
        gained = defaultdict(int)
        counted = Counter()
        pairs = Counter()
        present = set()

        for game in period:
            a, b, winner = game["a"], game["b"], game["winner"]
            if game["forfeit"]:
                present.add(winner)
                continue
            present.update((a, b))
            if start[a] is None and start[b] is None:
                continue
            pair = frozenset((a, b))
            pairs[pair] += 1
            if pairs[pair] > data["pair_limit"]:
                continue
            for me, other in ((a, b), (b, a)):
                result = 0 if winner is None else 1 if winner == me else -1
                if start[me] is None:
                    worth[me] += start[other] + 400 * result
                    counted[me] += 1
                elif start[other] is not None:
                    difference = max(-400, min(400, start[me] - start[other]))
                    gained[me] += 500 * result - difference
                    counted[me] += 1

        for name in names:
            if start[name] is None:
                games[name] += counted[name]
                if games[name] >= data["min_games"]:
                    rating[name] = peak[name] = worth[name] // games[name]
                continue
            if name in present:
                idle[name] = 0
                if peak[name] >= data["top"]:
                    factor = 10
                elif games[name] < data["new_until"]:
                    factor = 40
                else:
                    factor = 20
                rating[name] += rounded(gained[name] * factor, 1000)
                games[name] += counted[name]
                peak[name] = max(peak[name], rating[name])
            else:
                idle[name] += 1
                if idle[name] > data["grace"] and rating[name] > data["floor"]:
                    rating[name] = max(data["floor"], rating[name] - data["decay"])

    rated = sorted((n for n in names if rating[n] is not None), key=lambda n: (-rating[n], games[n], n))
    unrated = sorted(n for n in names if rating[n] is None)
    return [{"name": n, "rating": rating[n], "peak": peak[n], "games": games[n]} for n in rated + unrated]

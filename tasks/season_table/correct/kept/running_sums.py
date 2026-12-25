"""Running sums of the points list, named tuples, and a rank counted from the players who are better."""
from collections import Counter, defaultdict
from datetime import date
from itertools import accumulate
from typing import NamedTuple


class Result(NamedTuple):
    points: int
    day: date
    place: int | None


class Standing(NamedTuple):
    score: tuple
    player: str
    starts: int
    dropped: list


def standing(player, results, best):
    by_worth = sorted(results, key=lambda r: (r.place is not None, -r.points, -r.day.toordinal()))
    # Disqualifications come first, so cutting the list can only reach them if there are more than `best`.
    cut = max(best, sum(r.place is None for r in results))
    counted, dropped = by_worth[:cut], by_worth[cut:]
    score = (
        sum(r.points for r in counted),
        sum(r.place == 1 for r in counted),
        sum(r.points for r in results),
    )
    return Standing(score, player, len(results), sorted(r.day for r in dropped))


def solve(data):
    padded = data["points"] + [0] * 60
    running = [0, *accumulate(padded)]
    half_until = date.fromisoformat(data["half_until"])

    results = defaultdict(list)
    for event in data["events"]:
        day = date.fromisoformat(event["day"])
        sharing = Counter(r["place"] for r in event["results"])
        for r in event["results"]:
            place, points = r["place"], 0
            if place is not None:
                total = running[place - 1 + sharing[place]] - running[place - 1]
                points = total // sharing[place]
                if day <= half_until:
                    points = points // 2 + points % 2
            results[r["player"]].append(Result(points, day, place))

    table = [standing(player, results[player], data["best"]) for player in sorted(results)]
    scores = [s.score for s in table if s.starts >= data["min_starts"]]
    rows = []
    for s in table:
        rank = 1 + sum(other > s.score for other in scores) if s.starts >= data["min_starts"] else None
        rows.append({"rank": rank, "player": s.player, "points": s.score[0], "starts": s.starts,
                     "dropped": [day.isoformat() for day in s.dropped]})
    rows.sort(key=lambda row: (row["rank"] is None, row["rank"] or 0))
    return rows

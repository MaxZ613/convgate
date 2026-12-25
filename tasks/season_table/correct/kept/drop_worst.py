"""Starts from all results of a player and takes out the worst one until few enough are left."""
from fractions import Fraction
from itertools import groupby
from math import ceil, floor


class Player:
    def __init__(self, name):
        self.name = name
        self.counting = {}  # day: (points, place)
        self.dropped = []
        self.everything = 0
        self.starts = 0

    def add(self, day, points, place):
        self.counting[day] = (points, place)
        self.everything += points
        self.starts += 1

    def trim(self, best):
        while len(self.counting) > best:
            candidates = [(points, day) for day, (points, place) in self.counting.items() if place is not None]
            if not candidates:
                break
            _, day = min(candidates)
            del self.counting[day]
            self.dropped.append(day)

    def score(self):
        points = sum(points for points, _ in self.counting.values())
        firsts = [place for _, place in self.counting.values()].count(1)
        return points, firsts, self.everything


def solve(data):
    worth = dict(enumerate(data["points"], start=1))
    players = {}

    for event in data["events"]:
        factor = Fraction(1, 2) if event["day"] <= data["half_until"] else 1
        finishers = sorted((r for r in event["results"] if r["place"] is not None), key=lambda r: r["place"])
        awards = [(r["player"], None, 0) for r in event["results"] if r["place"] is None]
        for place, group in groupby(finishers, key=lambda r: r["place"]):
            names = [r["player"] for r in group]
            pot = sum(worth.get(place + step, 0) for step in range(len(names)))
            share = ceil(floor(Fraction(pot, len(names))) * factor)
            awards += [(name, place, share) for name in names]
        for name, place, share in awards:
            if name not in players:
                players[name] = Player(name)
            players[name].add(event["day"], share, place)

    alphabetical = [players[name] for name in sorted(players)]
    for player in alphabetical:
        player.trim(data["best"])

    def row(player, rank):
        return {"rank": rank, "player": player.name, "points": player.score()[0], "starts": player.starts,
                "dropped": sorted(player.dropped)}

    ranked = [player for player in alphabetical if player.starts >= data["min_starts"]]
    ranked.sort(key=Player.score, reverse=True)  # keeps the alphabetical order of equal players
    table = []
    rank = 1
    for _, group in groupby(ranked, key=Player.score):
        group = list(group)
        table += [row(player, rank) for player in group]
        rank += len(group)
    return table + [row(player, None) for player in alphabetical if player.starts < data["min_starts"]]

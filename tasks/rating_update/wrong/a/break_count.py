"""Wrong: the decay starts one period early, in the last period of `grace`."""


class Player:
    def __init__(self, row):
        self.name = row["name"]
        self.rating = row["rating"]
        self.peak = row["peak"]
        self.games = row["games"]
        self.collected = 0  # total worth, while there is no rating; self.games counts them
        self.absences = 0
        self.open_period()

    def open_period(self):
        self.start = self.rating
        self.surplus = 0
        self.new_games = 0
        self.took_part = False

    def meet(self, other, points):
        """A rated game. `points` is 1000, 500 or 0."""
        if other.start is None:
            return
        self.new_games += 1
        if self.start is None:
            self.collected += other.start + (points - 500) * 4 // 5
        else:
            self.surplus += points - 500 - min(max(self.start - other.start, -400), 400)

    def close_period(self, data):
        if self.start is None:
            self.games += self.new_games
            if self.games >= data["min_games"]:
                self.rating = self.peak = self.collected // self.games
            return
        factor = 10 if self.peak >= data["top"] else 40 if self.games < data["new_until"] else 20
        whole, rest = divmod(abs(self.surplus) * factor, 1000)
        change = whole + (rest >= 500)
        self.rating += change if self.surplus > 0 else -change
        self.games += self.new_games
        if self.took_part:
            self.absences = 0
        else:
            self.absences += 1
            if self.absences >= data["grace"] and self.rating > data["floor"]:
                self.rating = max(self.rating - data["decay"], data["floor"])
        self.peak = max(self.peak, self.rating)


def solve(data):
    players = {row["name"]: Player(row) for row in data["players"]}
    for games in data["periods"]:
        for player in players.values():
            player.open_period()
        pairs = {}
        for game in games:
            a, b, winner = players[game["a"]], players[game["b"]], game["winner"]
            if game["forfeit"]:
                players[winner].took_part = True
                continue
            a.took_part = b.took_part = True
            if a.start is None and b.start is None:
                continue
            pair = tuple(sorted((a.name, b.name)))
            pairs[pair] = pairs.get(pair, 0) + 1
            if pairs[pair] <= data["pair_limit"]:
                points = 500 if winner is None else 1000 if winner == a.name else 0
                a.meet(b, points)
                b.meet(a, 1000 - points)
        for player in players.values():
            player.close_period(data)

    def place(player):
        if player.rating is None:
            return (1, 0, 0, player.name)
        return (0, -player.rating, player.games, player.name)

    return [{"name": p.name, "rating": p.rating, "peak": p.peak, "games": p.games}
            for p in sorted(players.values(), key=place)]

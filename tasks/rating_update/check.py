"""The reference answer, and the check the graders use. Every input has exactly one answer."""


def _rounded(points):
    """points / 1000 to the nearest whole number, halves away from zero."""
    size = (abs(points) + 500) // 1000
    return size if points >= 0 else -size


def _rated_games(data, games, start):
    """The rated games of one period. `start` holds the ratings at its start."""
    met = {}
    for game in games:
        if game["forfeit"] or (start[game["a"]] is None and start[game["b"]] is None):
            continue
        pair = frozenset((game["a"], game["b"]))
        met[pair] = met.get(pair, 0) + 1
        if met[pair] <= data["pair_limit"]:
            yield game


def _factor(data, player):
    if player["peak"] >= data["top"]:
        return 10
    return 40 if player["games"] < data["new_until"] else 20


def reference(data):
    players = {player["name"]: player | {"worth": [], "away": 0} for player in data["players"]}
    for games in data["periods"]:
        start = {name: player["rating"] for name, player in players.items()}
        sums = dict.fromkeys(players, 0)
        counts = dict.fromkeys(players, 0)
        for game in _rated_games(data, games, start):
            for name, other in ((game["a"], game["b"]), (game["b"], game["a"])):
                sign = 0 if game["winner"] is None else 1 if game["winner"] == name else -1
                if start[name] is None:
                    players[name]["worth"].append(start[other] + 400 * sign)
                elif start[other] is not None:
                    gap = max(-400, min(400, start[name] - start[other]))
                    sums[name] += 500 * sign - gap
                    counts[name] += 1

        present = set()
        for game in games:
            present |= {game["winner"]} if game["forfeit"] else {game["a"], game["b"]}

        for name, player in players.items():
            if start[name] is None:
                worth = player["worth"]
                if len(worth) >= data["min_games"]:
                    player["rating"] = player["peak"] = sum(worth) // len(worth)
                    player["games"] = len(worth)
                continue
            player["rating"] += _rounded(sums[name] * _factor(data, player))
            player["games"] += counts[name]
            player["away"] = 0 if name in present else player["away"] + 1
            if player["away"] > data["grace"]:
                player["rating"] = min(player["rating"], max(data["floor"], player["rating"] - data["decay"]))
            player["peak"] = max(player["peak"], player["rating"])

    rows = []
    for name, player in players.items():
        games = len(player["worth"]) if player["rating"] is None else player["games"]
        rows.append({"name": name, "rating": player["rating"], "peak": player["peak"], "games": games})
    rated = sorted((row for row in rows if row["rating"] is not None),
                   key=lambda row: (-row["rating"], row["games"], row["name"]))
    return rated + sorted((row for row in rows if row["rating"] is None), key=lambda row: row["name"])


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} players"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"player {i}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"player {i}: {key} is not {want[key]}"
    return None

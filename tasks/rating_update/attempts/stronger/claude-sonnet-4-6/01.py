def solve(data):
    import math
    from collections import defaultdict

    players_data = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_val = data["floor"]

    rating = {}
    peak = {}
    games = {}
    collected = {}
    no_play_streak = {}

    for p in players_data:
        name = p["name"]
        rating[name] = p["rating"]
        peak[name] = p["peak"]
        games[name] = p["games"]
        collected[name] = []
        no_play_streak[name] = 0

    def round_haz(x):
        if x >= 0:
            return math.floor(x + 0.5)
        else:
            return math.ceil(x - 0.5)

    for period_games in periods:
        start_rating = dict(rating)
        start_peak = dict(peak)
        start_games = dict(games)

        pair_count = defaultdict(int)
        rated_games = []

        for game in period_games:
            a, b = game["a"], game["b"]
            forfeit = game["forfeit"]

            if forfeit:
                rated_games.append(None)
                continue

            if start_rating[a] is None and start_rating[b] is None:
                rated_games.append(None)
                continue

            pair_key = tuple(sorted([a, b]))
            if pair_count[pair_key] >= pair_limit:
                rated_games.append(None)
                continue

            pair_count[pair_key] += 1
            rated_games.append(game)

        played = set()
        for game in period_games:
            a, b = game["a"], game["b"]
            forfeit = game["forfeit"]
            winner = game["winner"]
            if forfeit:
                played.add(winner)
            else:
                played.add(a)
                played.add(b)

        score_delta = defaultdict(float)
        rated_count = defaultdict(int)
        new_collected = defaultdict(list)

        for game in rated_games:
            if game is None:
                continue
            a, b = game["a"], game["b"]
            winner = game["winner"]
            ra = start_rating[a]
            rb = start_rating[b]

            if winner == a:
                sa, sb = 1000, 0
            elif winner == b:
                sa, sb = 0, 1000
            else:
                sa, sb = 500, 500

            if ra is not None and rb is not None:
                diff_a = max(-400, min(400, ra - rb))
                diff_b = max(-400, min(400, rb - ra))
                score_delta[a] += sa - (500 + diff_a)
                score_delta[b] += sb - (500 + diff_b)
                rated_count[a] += 1
                rated_count[b] += 1
            elif ra is not None and rb is None:
                worth = ra + (400 if winner == b else -400)
                new_collected[b].append(worth)
            elif ra is None and rb is not None:
                worth = rb + (400 if winner == a else -400)
                new_collected[a].append(worth)

        new_rating = dict(rating)
        new_peak = dict(peak)
        new_games = dict(games)
        newly_rated = set()

        for name in rating:
            if start_rating[name] is not None:
                d = score_delta.get(name, 0)
                r = rated_count.get(name, 0)

                if start_peak[name] is not None and start_peak[name] >= top:
                    factor = 10
                elif start_games[name] < new_until:
                    factor = 40
                else:
                    factor = 20

                change = round_haz(d * factor / 1000)
                new_rating[name] = rating[name] + change
                new_games[name] = games[name] + r

        for name, worths in new_collected.items():
            collected[name].extend(worths)

        for name in list(rating.keys()):
            if start_rating[name] is None and len(collected[name]) >= min_games:
                avg = sum(collected[name]) / len(collected[name])
                new_r = math.floor(avg)
                new_rating[name] = new_r
                new_peak[name] = new_r
                new_games[name] = len(collected[name])
                collected[name] = []
                newly_rated.add(name)

        for name in rating:
            if start_rating[name] is not None:
                if name in played:
                    no_play_streak[name] = 0
                else:
                    no_play_streak[name] += 1
                    if no_play_streak[name] > grace:
                        if new_rating[name] > floor_val:
                            new_rating[name] = max(floor_val, new_rating[name] - decay)
            elif name in newly_rated:
                no_play_streak[name] = 0

        for name in rating:
            if new_rating[name] is not None:
                if new_peak[name] is None:
                    new_peak[name] = new_rating[name]
                elif new_rating[name] > new_peak[name]:
                    new_peak[name] = new_rating[name]

        rating = new_rating
        peak = new_peak
        games = new_games

    with_rating = []
    without_rating = []

    for name in rating:
        if rating[name] is not None:
            with_rating.append({
                "name": name,
                "rating": int(rating[name]),
                "peak": int(peak[name]),
                "games": int(games[name])
            })
        else:
            without_rating.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": int(len(collected[name]))
            })

    with_rating.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    without_rating.sort(key=lambda x: x["name"])

    return with_rating + without_rating

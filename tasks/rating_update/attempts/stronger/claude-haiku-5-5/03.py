import math

def _round_half_away(x):
    # x is a rational-ish float; use integer arithmetic where possible
    if x >= 0:
        return int(math.floor(x + 0.5))
    else:
        return -int(math.floor(-x + 0.5))

def solve(data):
    players_in = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_v = data["floor"]

    names = [p["name"] for p in players_in]
    rating = {}
    peak = {}
    games = {}
    for p in players_in:
        n = p["name"]
        rating[n] = p["rating"]
        peak[n] = p["peak"]
        games[n] = p["games"] if p["rating"] is not None else 0

    # collected games for unrated players: list of worth values
    collected = {n: [] for n in names}
    # inactivity tracking for rated players: consecutive idle periods
    idle = {n: 0 for n in names}
    # whether a player has had a rating during the periods so far (for decay counting)
    has_rating_since = {n: (rating[n] is not None) for n in names}

    for period in periods:
        # determine rating snapshot at start
        start = dict(rating)

        # participation
        played = set()
        for g in period:
            a, b, w, ff = g["a"], g["b"], g["winner"], g["forfeit"]
            if ff:
                if w is not None:
                    played.add(w)
            else:
                played.add(a)
                played.add(b)

        # filter rated games
        pair_count = {}
        rated = []  # (a, b, result for a: 1,0.5,0)
        for g in period:
            a, b, w, ff = g["a"], g["b"], g["winner"], g["forfeit"]
            if ff:
                continue
            # both unrated at start -> not rated
            if start[a] is None and start[b] is None:
                continue
            key = (a, b) if a < b else (b, a)
            c = pair_count.get(key, 0)
            if c >= pair_limit:
                continue
            pair_count[key] = c + 1
            if w is None:
                sa = 500
            elif w == a:
                sa = 1000
            else:
                sa = 0
            rated.append((a, b, sa))

        # accumulate changes for rated players
        delta_sum = {n: 0 for n in names}
        rated_count = {n: 0 for n in names}
        for a, b, sa in rated:
            ra, rb = start[a], start[b]
            # a's perspective
            if ra is not None and rb is not None:
                diff = ra - rb
                diff = max(-400, min(400, diff))
                exp_a = 500 + diff
                delta_sum[a] += sa - exp_a
                delta_sum[b] += (1000 - sa) - (500 - diff)
                rated_count[a] += 1
                rated_count[b] += 1
            elif ra is None and rb is not None:
                # a unrated: collect worth
                worth = rb + (400 if sa == 1000 else (-400 if sa == 0 else 0))
                if sa == 500:
                    worth = rb  # draw: no +/-400 specified; use opponent rating
                collected[a].append(worth)
            elif rb is None and ra is not None:
                worth = ra + (400 if (1000 - sa) == 1000 else (-400 if (1000 - sa) == 0 else 0))
                if sa == 500:
                    worth = ra
                collected[b].append(worth)
            # both unrated are excluded already

        # apply rating changes for rated players (based on start ratings)
        for n in names:
            if start[n] is not None and rated_count[n] > 0:
                if peak[n] is not None and peak[n] >= top:
                    factor = 10
                elif games[n] < new_until:
                    factor = 40
                else:
                    factor = 20
                change = _round_half_away(delta_sum[n] * factor / 1000.0)
                rating[n] = start[n] + change
                games[n] += rated_count[n]

        # update games for rated games? (counted above for rated players with rated vs rated)
        # games for rated players: rated games against opponents with rating counted above

        # unrated players: check for becoming rated
        for n in names:
            if rating[n] is None and start[n] is None:
                if len(collected[n]) >= min_games:
                    total = sum(collected[n])
                    cnt = len(collected[n])
                    r = total // cnt
                    rating[n] = r
                    peak[n] = r
                    games[n] = cnt
                    has_rating_since[n] = True

        # peaks
        for n in names:
            if rating[n] is not None:
                if peak[n] is None or rating[n] > peak[n]:
                    peak[n] = rating[n]

        # inactivity decay
        for n in names:
            if rating[n] is None:
                continue
            if n in played:
                idle[n] = 0
                continue
            if start[n] is None:
                # just got rating this period; not counted as idle
                idle[n] = 0
                continue
            idle[n] += 1
            if idle[n] > grace:
                if rating[n] > floor_v:
                    rating[n] = max(floor_v, rating[n] - decay)

    out = []
    rated_list = [n for n in names if rating[n] is not None]
    unrated_list = [n for n in names if rating[n] is None]
    rated_list.sort(key=lambda n: (-rating[n], games[n], n))
    unrated_list.sort()
    for n in rated_list:
        out.append({"name": n, "rating": int(rating[n]), "peak": int(peak[n]), "games": int(games[n])})
    for n in unrated_list:
        out.append({"name": n, "rating": None, "peak": None, "games": int(len(collected[n]))})
    return out

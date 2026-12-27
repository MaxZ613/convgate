def solve(data):
    from fractions import Fraction  # not needed, but kept minimal
    players = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor = data["floor"]

    def rround(x):
        # round to nearest integer, half away from zero; x is a Fraction-like rational
        # we use integer arithmetic: x given as (num, den) with den > 0
        num, den = x
        if num >= 0:
            return (2 * num + den) // (2 * den)
        else:
            return -((-2 * num + den) // (2 * den))

    names = [p["name"] for p in players]
    rating = {}
    peak = {}
    games = {}
    for p in players:
        n = p["name"]
        rating[n] = p["rating"]
        peak[n] = p["peak"]
        games[n] = p["games"]

    # collected games for unrated players: list of worth values
    collected = {n: [] for n in names}
    # for grace/decay tracking: periods since last play for rated players
    idle = {n: 0 for n in names}
    # whether a player has been seen having rating (for decay counting)
    # decay only counts periods after a player had a rating; rating exists -> counted
    # periods before first period not counted (we just start counting in loop)

    for period in periods:
        # ratings at start of period
        start = dict(rating)
        # participation
        played = set()
        for g in period:
            a, b, w, f = g["a"], g["b"], g["winner"], g["forfeit"]
            if f:
                played.add(w)
            else:
                played.add(a)
                played.add(b)

        # determine rated games
        pair_count = {}
        rated = []
        for g in period:
            a, b, w, f = g["a"], g["b"], g["winner"], g["forfeit"]
            if f:
                continue
            if start[a] is None and start[b] is None:
                continue
            key = (min(a, b), max(a, b))
            c = pair_count.get(key, 0)
            pair_count[key] = c + 1
            if c >= pair_limit:
                continue
            rated.append(g)

        # accumulate per player
        # for rated players: sums of (score - expected) with rating-vs-rating games
        delta_sum = {n: Fraction(0) for n in names}
        rated_cnt = {n: 0 for n in names}  # games added to games count (vs rated opponents or any?)
        unrated_collect = {n: [] for n in names}
        for g in rated:
            a, b, w = g["a"], g["b"], g["winner"]
            if w is None:
                sa, sb = 500, 500
            elif w == a:
                sa, sb = 1000, 0
            else:
                sa, sb = 0, 1000
            ra, rb = start[a], start[b]
            if ra is not None and rb is not None:
                for me, other, s, ro in ((a, b, sa, rb), (b, a, sb, ra)):
                    diff = start[me] - ro
                    if diff > 400:
                        diff = 400
                    elif diff < -400:
                        diff = -400
                    exp = 500 + diff
                    delta_sum[me] += Fraction(s - exp)
                    rated_cnt[me] += 1
            else:
                # one side unrated
                for me, other, s, ro in ((a, b, sa, rb), (b, a, sb, ra)):
                    if start[me] is None:
                        if ro is not None:
                            # opponent has rating
                            worth = ro + (400 if s == 1000 else (-400 if s == 0 else 0))
                            unrated_collect[me].append(worth)
                    # rated player vs unrated opponent: no rating change, no games count
                    
        # apply rating changes
        for n in names:
            if start[n] is not None and rated_cnt[n] > 0:
                st = start[n]
                if peak[n] is not None and peak[n] >= top:
                    factor = 10
                elif games[n] < new_until:
                    factor = 40
                else:
                    factor = 20
                x = delta_sum[n] * factor / 1000
                num, den = x.numerator, x.denominator
                change = rround((num, den))
                rating[n] = st + change
                games[n] += rated_cnt[n]
                if peak[n] is None or rating[n] > peak[n]:
                    peak[n] = rating[n]

        # unrated players collect
        for n in names:
            if start[n] is None and unrated_collect[n]:
                collected[n].extend(unrated_collect[n])
                if len(collected[n]) >= min_games and rating[n] is None:
                    vals = collected[n]
                    avg = sum(vals) // len(vals)
                    rating[n] = avg
                    peak[n] = avg
                    games[n] = len(vals)

        # decay for inactive rated players
        for n in names:
            if rating[n] is None:
                continue
            if n in played:
                idle[n] = 0
            else:
                idle[n] += 1
                if idle[n] > grace and rating[n] > floor:
                    rating[n] = max(floor, rating[n] - decay)

    # Note: players who got rating this period were unrated at start; their idle
    # counting begins with subsequent periods, which is consistent with the rules.

    out_rated = []
    out_unrated = []
    for n in names:
        if rating[n] is not None:
            out_rated.append({"name": n, "rating": int(rating[n]), "peak": int(peak[n]), "games": int(games[n])})
        else:
            out_unrated.append({"name": n, "rating": None, "peak": None, "games": len(collected[n])})
    out_rated.sort(key=lambda d: (-d["rating"], d["games"], d["name"]))
    out_unrated.sort(key=lambda d: d["name"])
    return out_rated + out_unrated

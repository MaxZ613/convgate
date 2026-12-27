from collections import defaultdict


def _round_half_away(x_num, x_den):
    # round x_num / x_den to nearest integer, half away from zero
    if x_den < 0:
        x_num, x_den = -x_num, -x_den
    if x_num >= 0:
        return (2 * x_num + x_den) // (2 * x_den)
    else:
        return -((-2 * x_num + x_den) // (2 * x_den))


def solve(data):
    players_in = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor = data["floor"]

    names = [p["name"] for p in players_in]
    rating = {}
    peak = {}
    games = {}
    for p in players_in:
        n = p["name"]
        rating[n] = p["rating"]
        peak[n] = p["peak"]
        games[n] = p["games"]

    # collected games for unrated players: list of (opp_rating, result) where result 1 win, -1 loss
    collected = {n: [] for n in names}
    # periods since last participation for rated players (counted only after they had a rating)
    idle = {n: 0 for n in names}

    for period in periods:
        start = dict(rating)  # ratings at period start
        # Determine participation (any game, including forfeits per rules)
        participated = set()
        for g in period:
            a, b = g["a"], g["b"]
            w = g["winner"]
            if g["forfeit"]:
                participated.add(w)
            else:
                participated.add(a)
                participated.add(b)

        # Pair counts for rated-ness
        pair_count = defaultdict(int)
        # per-player sums of (score - expected) for rated players with ratings
        delta_sum = defaultdict(int)
        # per-player rated games count in this period (with rated opponents)
        rated_games_period = defaultdict(int)
        # counts of rated games per player for games bookkeeping
        for g in period:
            a, b = g["a"], g["b"]
            w = g["winner"]
            if g["forfeit"]:
                continue
            key = (a, b) if a < b else (b, a)
            pair_count[key] += 1
            if pair_count[key] > pair_limit:
                continue
            ra, rb = start[a], start[b]
            if ra is None and rb is None:
                continue
            # score
            if w is None:
                sa, sb = 500, 500
            elif w == a:
                sa, sb = 1000, 0
            else:
                sa, sb = 0, 1000
            if ra is not None and rb is not None:
                diff_a = max(-400, min(400, ra - rb))
                diff_b = -diff_a
                ea = 500 + diff_a
                eb = 500 + diff_b
                delta_sum[a] += sa - ea
                delta_sum[b] += sb - eb
                rated_games_period[a] += 1
                rated_games_period[b] += 1
            elif ra is not None and rb is None:
                # b unrated: collect for b; a's game not counted in a's games
                if w is None:
                    res_b = 0
                elif w == b:
                    res_b = 1
                else:
                    res_b = -1
                # opp rating for b is ra
                if w is None:
                    pass  # draws do not change a rating; b collects worth
                collected[b].append((ra, res_b))
            elif rb is not None and ra is None:
                if w is None:
                    res_a = 0
                elif w == a:
                    res_a = 1
                else:
                    res_a = -1
                collected[a].append((rb, res_a))

        # Apply rating changes for rated players
        new_rating = dict(rating)
        for n in names:
            r = rating[n]
            if r is None:
                continue
            if n in delta_sum and delta_sum[n] != 0 or rated_games_period.get(n, 0) > 0:
                if peak[n] is not None and peak[n] >= top:
                    factor = 10
                elif games[n] < new_until:
                    factor = 40
                else:
                    factor = 20
                change = _round_half_away(delta_sum[n] * factor, 1000)
                new_rating[n] = r + change
                games[n] += rated_games_period.get(n, 0)

        # Note: games added for rated players happen only after the rating step (uses start-of-period factor)
        # Decay for idle periods
        for n in names:
            if rating[n] is None:
                continue
            if n in participated:
                idle[n] = 0
            else:
                idle[n] += 1
                if idle[n] > grace and new_rating[n] is not None and new_rating[n] > floor:
                    new_rating[n] = max(floor, new_rating[n] - decay)

        # Assign ratings to unrated players reaching min_games
        for n in names:
            if rating[n] is None and new_rating[n] is None:
                if len(collected[n]) >= min_games:
                    total = sum(opp + (400 if res == 1 else -400 if res == -1 else 0)
                                for opp, res in collected[n])
                    cnt = len(collected[n])
                    avg = total // cnt
                    new_rating[n] = avg
                    peak[n] = avg
                    games[n] = cnt
                    idle[n] = 0

        # Update peaks for rated players
        for n in names:
            if new_rating[n] is not None and rating[n] is not None:
                if new_rating[n] > peak[n]:
                    peak[n] = new_rating[n]

        rating = new_rating

    result = []
    rated = [n for n in names if rating[n] is not None]
    unrated = sorted(n for n in names if rating[n] is None)
    rated.sort(key=lambda n: (-rating[n], games[n], n))
    for n in rated:
        result.append({"name": n, "rating": rating[n], "peak": peak[n], "games": games[n]})
    for n in unrated:
        result.append({"name": n, "rating": None, "peak": None, "games": len(collected[n])})
    return result

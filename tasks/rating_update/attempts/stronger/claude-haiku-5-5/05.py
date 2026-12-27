import math


def _round_half_away(x):
    # x is a Fraction-like rational; we use integer arithmetic on numerator/denominator
    return x


def _round_div(num, den):
    # round num/den to nearest integer, half away from zero; den > 0
    if num >= 0:
        return (2 * num + den) // (2 * den)
    else:
        return -((-2 * num + den) // (2 * den))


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

    # collected games for unrated players: list of (opponent_rating_at_period_start, result) where result is +400/-400
    collected = {n: [] for n in names}
    # inactivity tracking for rated players
    idle_run = {n: 0 for n in names}
    seen_any = False  # whether we've processed at least one period

    for period in periods:
        seen_any = True
        start = dict(rating)  # ratings at period start
        # pair counts within this period (unordered pair key)
        pair_count = {}
        active = set()
        # rated game lists per player: list of (opp, score_x1000)
        rated_games = {n: [] for n in names}
        # games for unrated players collected this period (deferred)
        unrated_new = {n: [] for n in names}

        for g in period:
            a, b, w, ff = g["a"], g["b"], g["winner"], g["forfeit"]
            # participation
            if ff:
                if w is not None:
                    active.add(w)
            else:
                active.add(a)
                active.add(b)
            if ff:
                continue
            key = (a, b) if a < b else (b, a)
            pair_count[key] = pair_count.get(key, 0) + 1
            if pair_count[key] > pair_limit:
                continue
            ra, rb = start[a], start[b]
            if ra is None and rb is None:
                continue
            # score for a and b
            if w is None:
                sa, sb = 500, 500
            elif w == a:
                sa, sb = 1000, 0
            else:
                sa, sb = 0, 1000
            if ra is not None and rb is not None:
                rated_games[a].append((rb, sa))
                rated_games[b].append((ra, sb))
                games_inc = True
            else:
                # one side unrated
                if ra is None:
                    # a unrated, b rated
                    unrated_new[a].append((rb, sa))
                if rb is None:
                    unrated_new[b].append((ra, sb))

        # apply rated-player changes
        newrating = dict(rating)
        for n in names:
            if start[n] is None:
                continue
            total = 0
            cnt_added = 0
            for opp_r, s in rated_games[n]:
                d = start[n] - opp_r
                if d > 400:
                    d = 400
                elif d < -400:
                    d = -400
                exp = 500 + d
                total += (s - exp)
                cnt_added += 1
            if cnt_added:
                if start[n] >= top:
                    factor = 10
                elif games[n] < new_until:
                    factor = 40
                else:
                    factor = 20
                change = _round_div(total * factor, 1000)
                newrating[n] = start[n] + change
        # update games and peaks for rated players
        for n in names:
            if start[n] is None:
                continue
            cnt_added = len(rated_games[n])
            if cnt_added:
                games[n] += cnt_added
            r = newrating[n]
            if r > peak[n]:
                peak[n] = r
        rating = newrating

        # inactivity for rated players (periods counted from now on)
        for n in names:
            if rating[n] is None:
                continue
            if n in active:
                idle_run[n] = 0
            else:
                idle_run[n] += 1
                if idle_run[n] > grace:
                    if rating[n] > floor:
                        rating[n] = max(floor, rating[n] - decay)

        # collect unrated games and assign ratings
        for n in names:
            if rating[n] is not None:
                continue
            for opp_r, s in unrated_new[n]:
                collected[n].append(opp_r + (400 if s == 1000 else -400 if s == 0 else 0))
            # for draws, worth is opponent rating (0 offset)
        for n in names:
            if rating[n] is not None:
                continue
            if len(collected[n]) >= min_games:
                avg = sum(collected[n]) // len(collected[n])
                rating[n] = avg
                peak[n] = avg
                games[n] = len(collected[n])
                idle_run[n] = 0

    # Build output
    rated = [n for n in names if rating[n] is not None]
    unrated = [n for n in names if rating[n] is None]
    rated.sort(key=lambda n: (-rating[n], games[n], n))
    unrated.sort()
    out = []
    for n in rated:
        out.append({"name": n, "rating": int(rating[n]), "peak": int(peak[n]), "games": int(games[n])})
    for n in unrated:
        out.append({"name": n, "rating": None, "peak": None, "games": len(collected[n])})
    return out

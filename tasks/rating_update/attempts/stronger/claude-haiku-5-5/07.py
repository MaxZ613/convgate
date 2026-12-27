import math


def _round_half_away(x):
    # x is a rational value given as numerator/denominator pair handled by caller
    raise NotImplementedError


def _div_round_half_away(num, den):
    # round num/den to nearest integer, half away from zero; den > 0
    if den < 0:
        num, den = -num, -den
    if num >= 0:
        return (2 * num + den) // (2 * den)
    else:
        return -((2 * (-num) + den) // (2 * den))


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

    # collected games for unrated players: list of (worth_base, result) where result 1 win, -1 loss
    collected = {n: [] for n in names}
    # per-player count of consecutive idle periods (only for rated players); track periods since rated
    idle_run = {n: 0 for n in names}

    for period in periods:
        start_rating = dict(rating)
        pair_count = {}
        # per-player accumulators for rated games
        acc = {n: 0 for n in names}
        played = {n: False for n in names}
        rated_games_count = {n: 0 for n in names}
        # games to be recorded for unrated players
        unrated_collect = []  # (player, worth_base_result list)
        rated_list = []  # (a, b, sa) sa score for a

        for g in period:
            a = g["a"]
            b = g["b"]
            w = g["winner"]
            ff = g["forfeit"]
            if ff:
                # forfeit: not rated; counts as played for winner only
                if w is not None:
                    played[w] = True
                continue
            played[a] = True
            played[b] = True
            key = (a, b) if a < b else (b, a)
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            if w is None:
                sa = 500
            elif w == a:
                sa = 1000
            else:
                sa = 0
            ra = start_rating[a]
            rb = start_rating[b]
            if ra is None and rb is None:
                continue
            if ra is None:
                # b rated, a unrated: a collects game
                res = 1 if sa == 1000 else (-1 if sa == 0 else 0)
                if res != 0:
                    collected[a].append((rb, res))
                else:
                    collected[a].append((rb, 0))
                continue
            if rb is None:
                res = 1 if sa == 1000 else (-1 if sa == 0 else 0)
                collected[b].append((ra, -res))
                continue
            # both rated
            rated_list.append((a, b, sa))
            rated_games_count[a] += 1
            rated_games_count[b] += 1

        # compute changes using start ratings
        def factor(n):
            pk = peak[n]
            if pk is not None and pk >= top:
                return 10
            if games[n] < new_until:
                return 40
            return 20

        for a, b, sa in rated_list:
            ra = start_rating[a]
            rb = start_rating[b]
            d = ra - rb
            if d > 400:
                d = 400
            elif d < -400:
                d = -400
            ea = 500 + d
            sb = 1000 - sa
            eb = 500 - d
            acc[a] += sa - ea
            acc[b] += sb - eb

        new_rating = {}
        for n in names:
            if start_rating[n] is not None:
                if rated_games_count[n] > 0:
                    f = factor(n)
                    delta = _div_round_half_away(acc[n] * f, 1000)
                    new_rating[n] = start_rating[n] + delta
                else:
                    new_rating[n] = start_rating[n]
            else:
                new_rating[n] = None

        # games count update for rated players (against rated opponents)
        for n in names:
            if start_rating[n] is not None and rated_games_count[n] > 0:
                games[n] += rated_games_count[n]

        # apply ratings
        for n in names:
            if start_rating[n] is not None:
                rating[n] = new_rating[n]
                if peak[n] is None or rating[n] > peak[n]:
                    peak[n] = rating[n]

        # new ratings for unrated players
        for n in names:
            if start_rating[n] is None and rating[n] is None:
                if len(collected[n]) >= min_games:
                    total = 0
                    for base, res in collected[n]:
                        total += base + 400 * res
                    cnt = len(collected[n])
                    avg = total // cnt  # floor
                    rating[n] = avg
                    peak[n] = avg
                    games[n] = cnt
                    collected[n] = []

        # decay for rated players with no play
        for n in names:
            if start_rating[n] is not None:
                if played[n]:
                    idle_run[n] = 0
                else:
                    idle_run[n] += 1
                    if idle_run[n] > grace:
                        r = rating[n]
                        if r is not None and r > floor:
                            rating[n] = max(floor, r - decay)
            else:
                # player got rated this period: start idle counting from now
                if rating[n] is not None:
                    idle_run[n] = 0

    out = []
    rated = [n for n in names if rating[n] is not None]
    unrated = [n for n in names if rating[n] is None]
    rated.sort(key=lambda n: (-rating[n], games[n], n))
    unrated.sort()
    for n in rated:
        out.append({"name": n, "rating": int(rating[n]), "peak": int(peak[n]), "games": int(games[n])})
    for n in unrated:
        out.append({"name": n, "rating": None, "peak": None, "games": len(collected[n])})
    return out

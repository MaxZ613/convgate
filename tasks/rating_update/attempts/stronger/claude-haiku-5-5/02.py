import math


def _round_half_away(x):
    # x is a rational value represented as numerator/denominator pair handled by caller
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

    # collected games for unrated players: list of (opponent_rating_at_period_start, result) where result is +400/-400 adjusted
    collected = {n: [] for n in names}
    # for unrated players, number of collected games (counted as games)
    # periods-without-play tracking
    idle_streak = {n: 0 for n in names}
    # track whether player had rating before current period (rated at start)

    for period in periods:
        start_rating = dict(rating)  # ratings at start of period
        # participation
        played = set()
        for g in period:
            a, b, w, ff = g["a"], g["b"], g["winner"], g["forfeit"]
            if ff:
                if w is not None:
                    played.add(w)
                # loser not counted
            else:
                played.add(a)
                played.add(b)

        # determine rated games
        pair_count = {}
        rated = []  # (a, b, winner, rated_flag)
        for g in period:
            a, b, w, ff = g["a"], g["b"], g["winner"], g["forfeit"]
            if ff:
                continue
            key = (a, b) if a < b else (b, a)
            pair_count[key] = pair_count.get(key, 0) + 1
            if pair_count[key] > pair_limit:
                continue
            ra = start_rating[a]
            rb = start_rating[b]
            if ra is None and rb is None:
                continue
            rated.append((a, b, w))

        # rating changes for rated players
        sums = {}
        opp_games = {}  # games counted for rated players (against rated opponents)
        for a, b, w in rated:
            ra = start_rating[a]
            rb = start_rating[b]
            # for a
            if ra is not None and rb is not None:
                if w is None:
                    sa = 500
                elif w == a:
                    sa = 1000
                else:
                    sa = 0
                diff = ra - rb
                if diff > 400:
                    diff = 400
                elif diff < -400:
                    diff = -400
                exp = 500 + diff
                sums[a] = sums.get(a, 0) + (sa - exp)
                if w is None:
                    sb = 500
                elif w == b:
                    sb = 1000
                else:
                    sb = 0
                diff2 = -diff
                expb = 500 + diff2
                sums[b] = sums.get(b, 0) + (sb - expb)
                opp_games[a] = opp_games.get(a, 0) + 1
                opp_games[b] = opp_games.get(b, 0) + 1
            else:
                # one side unrated
                for me, opp, rop in ((a, b, rb), (b, a, ra)):
                    if start_rating[me] is None and start_rating[opp] is not None:
                        ro = start_rating[opp]
                        if w is None:
                            pass  # draws: worth ro + 0
                            collected[me].append(ro)
                        elif w == me:
                            collected[me].append(ro + 400)
                        else:
                            collected[me].append(ro - 400)
                        games[me] += 0  # added on rating assignment
                    elif start_rating[me] is not None and start_rating[opp] is None:
                        pass  # rated player vs unrated: no change, not counted
                # rated player vs unrated: not counted in games

        # apply changes to rated players
        for n in names:
            r0 = start_rating[n]
            if r0 is None:
                continue
            if n in sums:
                pk = peak[n]
                if r0 >= top:
                    f = 10
                elif games[n] < new_until:
                    f = 40
                else:
                    f = 20
                delta = _div_round_half_away(sums[n] * f, 1000)
                rating[n] = r0 + delta
                if rating[n] > peak[n]:
                    peak[n] = rating[n]
            if n in opp_games:
                games[n] += opp_games[n]

        # unrated players may get rating
        for n in names:
            if start_rating[n] is None and rating[n] is None:
                if len(collected[n]) >= min_games:
                    vals = collected[n]
                    avg = sum(vals) // len(vals)
                    rating[n] = avg
                    peak[n] = avg
                    games[n] = len(vals)

        # idle decay for rated players (those rated at start of period)
        for n in names:
            if start_rating[n] is None:
                continue
            if n in played:
                idle_streak[n] = 0
            else:
                idle_streak[n] += 1
                if idle_streak[n] > grace:
                    if rating[n] is not None and rating[n] > floor:
                        rating[n] = max(floor, rating[n] - decay)

    rated_list = []
    unrated_list = []
    for n in names:
        if rating[n] is not None:
            rated_list.append({"name": n, "rating": rating[n], "peak": peak[n], "games": games[n]})
        else:
            unrated_list.append({"name": n, "rating": None, "peak": None, "games": len(collected[n])})
    rated_list.sort(key=lambda d: (-d["rating"], d["games"], d["name"]))
    unrated_list.sort(key=lambda d: d["name"])
    return rated_list + unrated_list

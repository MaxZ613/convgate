from collections import defaultdict


def _round_half_away(x_num, den):
    # round x_num/den to nearest integer, half away from zero; den > 0
    if x_num >= 0:
        return (2 * x_num + den) // (2 * den)
    else:
        return -((2 * (-x_num) + den) // (2 * den))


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
    collected = defaultdict(list)
    # idle tracking for rated players: consecutive periods without play
    idle_run = {n: 0 for n in names}

    for period in periods:
        played = set()
        start = dict(rating)  # ratings at period start
        pair_count = defaultdict(int)
        # per player accumulated sum of (score*1000 - expected*1000)
        acc = defaultdict(int)
        rated_games_count = defaultdict(int)  # rated games with rated opponents, added to games
        rated_games_new = defaultdict(int)  # all rated games for games counter (rated+unrated-opponent ones excluded)

        for g in period:
            a, b, w, ff = g["a"], g["b"], g["winner"], g["forfeit"]
            # participation
            if ff:
                played.add(w)
            else:
                played.add(a)
                played.add(b)
            if ff:
                continue
            key = (a, b) if a < b else (b, a)
            pair_count[key] += 1
            if pair_count[key] > pair_limit:
                continue
            ra, rb = start[a], start[b]
            if ra is None and rb is None:
                continue
            if w is None:
                sa, sb = 500, 500
            elif w == a:
                sa, sb = 1000, 0
            else:
                sa, sb = 0, 1000
            if ra is None or rb is None:
                # one side unrated: collect for unrated side
                if ra is None:
                    # a unrated, b rated
                    res = 1 if sa == 1000 else (-1 if sa == 0 else 0)
                    if res != 0:
                        collected[a].append((rb + (400 if res == 1 else -400)))
                    # draw: worth opponent rating; spec says +400 win/-400 loss only; draws contribute opp rating
                    if res == 0:
                        collected[a].append(rb)
                else:
                    res = 1 if sb == 1000 else (-1 if sb == 0 else 0)
                    if res != 0:
                        collected[b].append((ra + (400 if res == 1 else -400)))
                    if res == 0:
                        collected[b].append(ra)
                continue
            # both rated
            d = ra - rb
            if d > 400:
                d = 400
            elif d < -400:
                d = -400
            ea = 500 + d
            eb = 500 - d
            acc[a] += sa - ea
            acc[b] += sb - eb
            rated_games_count[a] += 1
            rated_games_count[b] += 1

        # apply rating changes
        new_rating = dict(rating)
        for n in names:
            if start[n] is not None:
                if rated_games_count[n] > 0 or acc[n] != 0 or rated_games_count[n] == 0:
                    pass
                if rated_games_count[n] > 0:
                    if start[n] >= top and peak[n] is not None and peak[n] >= top:
                        factor = 10
                    elif games[n] < new_until:
                        factor = 40
                    else:
                        factor = 20
                    delta = _round_half_away(acc[n] * factor, 1000)
                    new_rating[n] = start[n] + delta
                    games[n] += rated_games_count[n]

        # idle decay and participation
        for n in names:
            if start[n] is None:
                continue
            if n in played:
                idle_run[n] = 0
            else:
                idle_run[n] += 1
                if idle_run[n] > grace:
                    cur = new_rating[n]
                    if cur > floor:
                        new_rating[n] = max(floor, cur - decay)

        # peaks and assign new ratings for unrated players
        for n in names:
            if start[n] is None:
                if len(collected[n]) >= min_games and rating[n] is None:
                    vals = collected[n]
                    avg = sum(vals) // len(vals)  # floor division
                    rating[n] = avg
                    peak[n] = avg
                    games[n] = len(vals)
                    idle_run[n] = 0
                    new_rating[n] = avg
                continue
            if new_rating[n] is not None and rating[n] is not None:
                rating[n] = new_rating[n]
                if rating[n] > peak[n]:
                    peak[n] = rating[n]
        # keep rating for players updated above
        for n in names:
            if start[n] is None and rating[n] is not None:
                pass

    rated = []
    unrated = []
    for n in names:
        if rating[n] is not None:
            rated.append({"name": n, "rating": int(rating[n]), "peak": int(peak[n]), "games": int(games[n])})
        else:
            unrated.append({"name": n, "rating": None, "peak": None, "games": len(collected[n])})
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated.sort(key=lambda x: x["name"])
    return rated + unrated

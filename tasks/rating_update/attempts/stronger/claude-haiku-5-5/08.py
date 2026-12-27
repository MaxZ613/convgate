import math


def _round_half_away(x):
    # x is a rational given as numerator/denominator pair handled below; here x is float-free integer division helper
    raise NotImplementedError


def _div_round_half_away(num, den):
    # round num/den to nearest integer, half away from zero; den > 0
    if den < 0:
        num, den = -num, -den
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
        games[n] = p["games"] if p["rating"] is not None else 0

    # per-player collected games for unrated players: list of worth values
    collected = {n: [] for n in names}
    collected_count = {n: 0 for n in names}
    # for unrated, games collected count is tracked; for those that get rating, games = collected count
    # Note: games for unrated players stays at collected count.
    for n in names:
        if rating[n] is None:
            games[n] = 0

    # idle tracking: consecutive periods without play, for rated players
    idle_run = {n: 0 for n in names}

    for period in periods:
        start_rating = dict(rating)
        played = set()
        pair_count = {}
        # per player accumulators for rated players
        acc_sum = {n: 0 for n in names}   # sum of (score - expected) * 1000 scaled: we accumulate scores and expected as ints
        rated_games_count = {n: 0 for n in names}  # rated games vs rated opponents (added to games)
        rated_any_count = {n: 0 for n in names}    # rated games (any opponent) for games increment
        # unrated collection entries this period
        unrated_entries = []  # (player, worth_base_list)

        for g in period:
            a, b, w, forfeit = g["a"], g["b"], g["winner"], g["forfeit"]
            if forfeit:
                played.add(w)
                # loser not counted as played
                continue
            played.add(a)
            played.add(b)
            key = (a, b) if a < b else (b, a)
            c = pair_count.get(key, 0)
            pair_count[key] = c + 1
            if c >= pair_limit:
                continue
            ra, rb = start_rating[a], start_rating[b]
            if ra is None and rb is None:
                continue
            if w is None:
                sa, sb = 500, 500
            elif w == a:
                sa, sb = 1000, 0
            else:
                sa, sb = 0, 1000
            if ra is None or rb is None:
                # one side unrated: rated player's game against unrated opp: no rating change, not added to games
                # unrated side collects the game
                if ra is None:
                    worth = rb + (400 if w == a else (-400 if w == b else 0))
                    # draw: worth is opponent rating (no +/-); spec says plus 400 for win, minus 400 for loss
                    unrated_entries.append((a, worth))
                else:
                    worth = ra + (400 if w == b else (-400 if w == a else 0))
                    unrated_entries.append((b, worth))
                continue
            # both rated
            diff_a = ra - rb
            diff_a = max(-400, min(400, diff_a))
            exp_a = 500 + diff_a
            diff_b = -diff_a
            exp_b = 500 + diff_b
            acc_sum[a] += sa - exp_a
            acc_sum[b] += sb - exp_b
            rated_games_count[a] += 1
            rated_games_count[b] += 1

        # apply rating changes for rated players
        for n in names:
            if start_rating[n] is None:
                continue
            if rated_games_count[n] > 0:
                r0 = start_rating[n]
                pk = peak[n]
                if pk is not None and pk >= top:
                    k = 10
                elif games[n] < new_until:
                    k = 40
                else:
                    k = 20
                delta = _div_round_half_away(acc_sum[n] * k, 1000)
                rating[n] = r0 + delta
                games[n] += rated_games_count[n]
                if peak[n] is None or rating[n] > peak[n]:
                    peak[n] = rating[n]

        # decay for rated players not playing
        for n in names:
            if start_rating[n] is None:
                continue
            if n in played:
                idle_run[n] = 0
            else:
                idle_run[n] += 1
                if idle_run[n] > grace and rating[n] is not None and rating[n] > floor:
                    rating[n] = max(floor, rating[n] - decay)

        # collect unrated games and assign ratings
        for n, worth in unrated_entries:
            collected[n].append(worth)
        for n in names:
            if rating[n] is None and len(collected[n]) >= min_games and start_rating[n] is None:
                vals = collected[n]
                avg = sum(vals) // len(vals)
                rating[n] = avg
                games[n] = len(vals)
                peak[n] = avg
                idle_run[n] = 0
            elif rating[n] is None:
                games[n] = len(collected[n])

    rated = [n for n in names if rating[n] is not None]
    unrated = [n for n in names if rating[n] is None]
    rated.sort(key=lambda n: (-rating[n], games[n], n))
    unrated.sort()
    out = []
    for n in rated:
        out.append({"name": n, "rating": int(rating[n]), "peak": int(peak[n]), "games": int(games[n])})
    for n in unrated:
        out.append({"name": n, "rating": None, "peak": None, "games": int(len(collected[n]))})
    return out

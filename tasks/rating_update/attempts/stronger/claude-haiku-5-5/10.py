import math
from collections import defaultdict


def _round_half_away(x):
    # x is a Fraction-like rational; we use exact integer arithmetic instead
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
        games[n] = p["games"]

    # collected games for unrated players: list of worth values
    collected = {n: [] for n in names}
    # number of consecutive idle periods for rated players
    idle = {n: 0 for n in names}
    # whether player has been rated at some point (for decay eligibility)
    # decay only applies to players with a rating; idle counter starts when rated
    # Track periods in which each player has been present since start of list
    for pi, period in enumerate(periods):
        start_rating = dict(rating)  # ratings at period start

        # Determine participation
        played = set()
        for g in period:
            a, b = g["a"], g["b"]
            if g["forfeit"]:
                w = g["winner"]
                played.add(w)
            else:
                played.add(a)
                played.add(b)

        # Count rated games per pair in this period
        pair_count = defaultdict(int)
        rated_games = []  # (a, b, winner, pair)
        unrated_collect = []  # (player, opponent, win_flag)
        for g in period:
            a, b = g["a"], g["b"]
            if g["forfeit"]:
                continue
            key = (a, b) if a < b else (b, a)
            pair_count[key] += 1
            if pair_count[key] > pair_limit:
                continue
            ra = start_rating[a]
            rb = start_rating[b]
            if ra is None and rb is None:
                continue
            w = g["winner"]
            if ra is not None and rb is not None:
                rated_games.append((a, b, w))
            else:
                # one side unrated
                if ra is None:
                    unrated_collect.append((a, b, w))
                else:
                    unrated_collect.append((b, a, w))

        # Compute rating changes for rated players
        sums = defaultdict(int)
        cnt_added = defaultdict(int)
        for a, b, w in rated_games:
            ra = start_rating[a]
            rb = start_rating[b]
            if w is None:
                sa = 500
                sb = 500
            elif w == a:
                sa, sb = 1000, 0
            else:
                sa, sb = 0, 1000
            da = max(-400, min(400, ra - rb))
            ea = 500 + da
            eb = 500 - da
            sums[a] += sa - ea
            sums[b] += sb - eb
            cnt_added[a] += 1
            cnt_added[b] += 1

        # factor per player (based on start-of-period state)
        changed = {}
        for n in names:
            if rating[n] is None:
                continue
            if n not in sums:
                continue
            if peak[n] is not None and peak[n] >= top:
                k = 10
            elif games[n] < new_until:
                k = 40
            else:
                k = 20
            delta = _div_round_half_away(sums[n] * k, 1000)
            changed[n] = rating[n] + delta

        # Apply rated changes
        for n, newr in changed.items():
            rating[n] = newr
            games[n] += cnt_added[n]

        # Unrated game collection (opponent rating at start of period)
        newly_rated = []
        for p_name, opp, w in unrated_collect:
            ro = start_rating[opp]
            if w == p_name:
                worth = ro + 400
            else:
                worth = ro - 400
            collected[p_name].append(worth)
        for n in names:
            if rating[n] is None and len(collected[n]) >= min_games and n not in newly_rated:
                newly_rated.append(n)
        for n in newly_rated:
            vals = collected[n]
            avg = sum(vals) // len(vals)
            rating[n] = avg
            peak[n] = avg
            games[n] = len(vals)

        # Peak update for players rated this period via changes
        for n in names:
            if rating[n] is not None and n in changed:
                if peak[n] is None or rating[n] > peak[n]:
                    peak[n] = rating[n]

        # Idle decay for rated players (not newly rated this period)
        for n in names:
            if n in newly_rated:
                idle[n] = 0
                continue
            if rating[n] is None:
                continue
            if n in played:
                idle[n] = 0
                continue
            # rated before this period (start_rating not None) and idle
            if start_rating[n] is None:
                idle[n] = 0
                continue
            idle[n] += 1
            if idle[n] > grace:
                if rating[n] > floor:
                    rating[n] = max(floor, rating[n] - decay)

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

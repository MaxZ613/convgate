def solve(data):
    players = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor = data["floor"]

    state = {}
    for p in players:
        state[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": [],  # list of worth values for unrated players
            "absent_streak": 0,  # periods not participated since having a rating (or since getting one)
        }

    def round_half_away_from_zero(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        # determine rated games
        pair_counts = {}
        rated_games = []
        for g in period:
            a, b = g["a"], g["b"]
            forfeit = g["forfeit"]
            if forfeit:
                continue
            sa = state[a]
            sb = state[b]
            if sa["rating"] is None and sb["rating"] is None:
                continue
            key = (a, b) if a < b else (b, a)
            cnt = pair_counts.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_counts[key] = cnt + 1
            rated_games.append(g)

        # determine participation (playing at least one game, rated or not)
        participated = set()
        for g in period:
            a, b = g["a"], g["b"]
            forfeit = g["forfeit"]
            winner = g["winner"]
            if forfeit:
                # counts as played for winner only
                participated.add(winner)
            else:
                participated.add(a)
                participated.add(b)

        # start-of-period snapshot for rated players: rating, peak
        start_rating = {name: s["rating"] for name, s in state.items()}
        start_peak = {name: s["peak"] for name, s in state.items()}
        start_games = {name: s["games"] for name, s in state.items()}

        # accumulate sum of (score - expected) for rated players with rating
        sum_diff = {}
        # accumulate games added count for rated players
        games_added = {}
        # collected games for unrated players: list of (worth)
        new_collected = {}

        for g in rated_games:
            a, b = g["a"], g["b"]
            winner = g["winner"]
            ra = start_rating[a]
            rb = start_rating[b]

            a_has = ra is not None
            b_has = rb is not None

            if a_has and b_has:
                # both have rating - standard ELO-like update
                if winner is None:
                    sa_score = 500
                    sb_score = 500
                elif winner == a:
                    sa_score = 1000
                    sb_score = 0
                else:
                    sa_score = 0
                    sb_score = 1000

                diff_ab = rb - ra
                if diff_ab > 400:
                    diff_ab = 400
                elif diff_ab < -400:
                    diff_ab = -400
                exp_a = 500 - diff_ab  # 500 + ra - rb, capped

                diff_ba = ra - rb
                if diff_ba > 400:
                    diff_ba = 400
                elif diff_ba < -400:
                    diff_ba = -400
                exp_b = 500 - diff_ba

                sum_diff[a] = sum_diff.get(a, 0) + (sa_score - exp_a)
                sum_diff[b] = sum_diff.get(b, 0) + (sb_score - exp_b)
                games_added[a] = games_added.get(a, 0) + 1
                games_added[b] = games_added.get(b, 0) + 1
            else:
                # one has rating, other doesn't
                if a_has:
                    rated_player = a
                    unrated_player = b
                    rated_rating = ra
                    if winner is None:
                        won = None
                    elif winner == unrated_player:
                        won = True
                    else:
                        won = False
                else:
                    rated_player = b
                    unrated_player = a
                    rated_rating = rb
                    if winner is None:
                        won = None
                    elif winner == unrated_player:
                        won = True
                    else:
                        won = False

                # unrated player's game worth
                if won is None:
                    worth = rated_rating
                elif won:
                    worth = rated_rating + 400
                else:
                    worth = rated_rating - 400

                new_collected.setdefault(unrated_player, []).append(worth)
                # rated player's rating doesn't change, not added to games

        # compute new ratings for rated players
        new_rating = {}
        for name, s in state.items():
            if start_rating[name] is not None:
                diff_sum = sum_diff.get(name, 0)
                if diff_sum != 0 or games_added.get(name, 0) > 0:
                    peak_val = start_peak[name]
                    if peak_val >= top:
                        factor = 10
                    elif start_games[name] < new_until:
                        factor = 40
                    else:
                        factor = 20
                    change = round_half_away_from_zero(diff_sum * factor / 1000)
                    new_rating[name] = start_rating[name] + change
                else:
                    new_rating[name] = start_rating[name]
            else:
                new_rating[name] = None

        # update games count for rated players (add games_added)
        for name in state:
            if start_rating[name] is not None:
                state[name]["games"] = start_games[name] + games_added.get(name, 0)

        # update collected for unrated players
        for name, worths in new_collected.items():
            state[name]["collected"].extend(worths)

        # apply new ratings (before peak/decay handling)
        for name in state:
            if start_rating[name] is not None:
                state[name]["rating"] = new_rating[name]

        # handle unrated players reaching min_games
        for name, s in state.items():
            if s["rating"] is None:
                if len(s["collected"]) >= min_games:
                    avg = sum(s["collected"]) / len(s["collected"])
                    import math
                    r = math.floor(avg)
                    s["rating"] = r
                    s["peak"] = r
                    s["games"] = len(s["collected"])
                    s["collected"] = []
                    # will be used from next period

        # handle decay / absence for players who had a rating at start of this period
        # a player had a rating "at the start" if start_rating[name] is not None
        for name, s in state.items():
            if start_rating[name] is not None:
                if name in participated:
                    s["absent_streak"] = 0
                else:
                    s["absent_streak"] += 1
                    if s["absent_streak"] > grace:
                        cur = s["rating"]
                        if cur > floor:
                            newr = cur - decay
                            if newr < floor:
                                newr = floor
                            s["rating"] = newr
            # if player didn't have rating at start, absent_streak stays 0 (not counted)
            # even if they just got a rating this period, grace period counting starts
            # from next period since "periods before player had rating are not counted"

        # update peak at end of period
        for name, s in state.items():
            if s["rating"] is not None:
                if s["peak"] is None or s["rating"] > s["peak"]:
                    s["peak"] = s["rating"]

    # build output
    rated_list = []
    unrated_list = []
    for name, s in state.items():
        if s["rating"] is not None:
            rated_list.append({"name": name, "rating": s["rating"], "peak": s["peak"], "games": s["games"]})
        else:
            unrated_list.append({"name": name, "rating": None, "peak": None, "games": len(s["collected"])})

    rated_list.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated_list.sort(key=lambda x: x["name"])

    return rated_list + unrated_list

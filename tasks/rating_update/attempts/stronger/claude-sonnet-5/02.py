def solve(data):
    players = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_ = data["floor"]

    state = {}
    for p in players:
        state[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": [],  # list of worth values for unrated players
            "noplay_streak": 0,  # consecutive periods without play, counted only once rated
        }

    def round_half_away(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        # determine rated games with pair_limit
        pair_count = {}
        rated_games = []
        for g in period:
            if g["forfeit"]:
                continue
            a, b = g["a"], g["b"]
            key = tuple(sorted((a, b)))
            ra = state[a]["rating"]
            rb = state[b]["rating"]
            if ra is None and rb is None:
                continue
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append(g)

        participated = set()
        for g in period:
            a, b = g["a"], g["b"]
            if g["forfeit"]:
                # counts as played for winner only
                participated.add(g["winner"])
            else:
                participated.add(a)
                participated.add(b)

        # start-of-period ratings snapshot
        start_rating = {name: st["rating"] for name, st in state.items()}
        start_peak = {name: st["peak"] for name, st in state.items()}

        # accumulate score diffs for rated players
        score_diff = {name: 0 for name in state}
        has_rated_game_counted = {name: 0 for name in state}  # count of games added to games at end

        for g in rated_games:
            a, b = g["a"], g["b"]
            ra = start_rating[a]
            rb = start_rating[b]
            winner = g["winner"]

            if ra is not None and rb is not None:
                # both rated
                # a's perspective
                diff_ab = rb - ra
                if diff_ab > 400:
                    diff_ab = 400
                if diff_ab < -400:
                    diff_ab = -400
                exp_a = 500 - diff_ab
                if winner is None:
                    score_a = 500
                elif winner == a:
                    score_a = 1000
                else:
                    score_a = 0
                score_diff[a] += (score_a - exp_a)
                has_rated_game_counted[a] += 1

                diff_ba = ra - rb
                if diff_ba > 400:
                    diff_ba = 400
                if diff_ba < -400:
                    diff_ba = -400
                exp_b = 500 - diff_ba
                if winner is None:
                    score_b = 500
                elif winner == b:
                    score_b = 1000
                else:
                    score_b = 0
                score_diff[b] += (score_b - exp_b)
                has_rated_game_counted[b] += 1
            else:
                # one rated, one not - collect for unrated player
                if ra is None:
                    unrated, rated_player, rated_val = a, b, rb
                else:
                    unrated, rated_player, rated_val = b, a, ra

                if winner is None:
                    worth = rated_val
                elif winner == unrated:
                    worth = rated_val + 400
                else:
                    worth = rated_val - 400
                state[unrated]["collected"].append(worth)
                # rated player's rating unaffected, not added to games

        # compute factor and apply changes for rated players
        new_ratings = {}
        for name, st in state.items():
            if start_rating[name] is None:
                continue
            if has_rated_game_counted[name] == 0:
                continue
            peak_val = start_peak[name]
            if peak_val is not None and peak_val >= top:
                factor = 10
            elif st["games"] < new_until:
                factor = 40
            else:
                factor = 20
            change = round_half_away(score_diff[name] * factor / 1000)
            new_ratings[name] = start_rating[name] + change

        # apply decay for players who didn't participate, only if they have rating
        # determine streak: reset if participated, else increment and maybe decay
        for name, st in state.items():
            if start_rating[name] is None:
                continue
            if name in participated:
                st["noplay_streak"] = 0
            else:
                st["noplay_streak"] += 1
                if st["noplay_streak"] > grace:
                    cur = new_ratings.get(name, start_rating[name])
                    if cur > floor_:
                        cur2 = cur - decay
                        if cur2 < floor_:
                            cur2 = floor_
                        new_ratings[name] = cur2

        # apply new ratings and update games count and peak
        for name, st in state.items():
            if start_rating[name] is None:
                continue
            if name in new_ratings:
                st["rating"] = new_ratings[name]
            if st["rating"] is not None and st["peak"] is not None and st["rating"] > st["peak"]:
                st["peak"] = st["rating"]
            st["games"] += has_rated_game_counted[name]

        # check unrated players for new rating assignment at end of period
        for name, st in state.items():
            if st["rating"] is None and len(st["collected"]) >= min_games:
                total = sum(st["collected"])
                avg = total / len(st["collected"])
                import math
                new_r = math.floor(avg)
                st["rating"] = new_r
                st["peak"] = new_r
                st["games"] = len(st["collected"])
                # collected stays as record but games set; clear collected? keep games count fixed now
                # future unrated games won't happen since now rated

    # build output
    result = []
    for name, st in state.items():
        if st["rating"] is not None:
            result.append({
                "name": name,
                "rating": st["rating"],
                "peak": st["peak"],
                "games": st["games"]
            })
        else:
            result.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(st["collected"])
            })

    rated = [r for r in result if r["rating"] is not None]
    unrated = [r for r in result if r["rating"] is None]

    rated.sort(key=lambda r: (-r["rating"], r["games"], r["name"]))
    unrated.sort(key=lambda r: r["name"])

    return rated + unrated

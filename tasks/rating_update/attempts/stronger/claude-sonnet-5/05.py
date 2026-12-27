def solve(data):
    import math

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
            "collected": [],
            "inactive_streak": 0,  # consecutive periods not participated, counted only while rated
        }

    def round_half_away(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for pidx, period in enumerate(periods):
        pair_count = {}
        rated_games = []
        participated = set()

        for g in period:
            a, b = g["a"], g["b"]
            winner = g["winner"]
            forfeit = g["forfeit"]

            if forfeit:
                participated.add(winner)
                continue

            participated.add(a)
            participated.add(b)

            key = tuple(sorted((a, b)))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue

            ra = state[a]["rating"]
            rb = state[b]["rating"]
            if ra is None and rb is None:
                continue

            pair_count[key] = cnt + 1
            rated_games.append(g)

        start_ratings = {name: state[name]["rating"] for name in state}
        start_peaks = {name: state[name]["peak"] for name in state}
        start_games_count = {name: state[name]["games"] for name in state}

        sum_diff = {}
        games_added = {}
        new_collected_entries = {}

        for g in rated_games:
            a, b = g["a"], g["b"]
            winner = g["winner"]

            ra = start_ratings[a]
            rb = start_ratings[b]

            if winner is None:
                score_a = 500
                score_b = 500
            elif winner == a:
                score_a = 1000
                score_b = 0
            else:
                score_a = 0
                score_b = 1000

            if ra is not None and rb is not None:
                diff_ab = rb - ra
                diff_ab = max(-400, min(400, diff_ab))
                expected_a = 500 - diff_ab

                diff_ba = ra - rb
                diff_ba = max(-400, min(400, diff_ba))
                expected_b = 500 - diff_ba

                sum_diff[a] = sum_diff.get(a, 0) + (score_a - expected_a)
                sum_diff[b] = sum_diff.get(b, 0) + (score_b - expected_b)
                games_added[a] = games_added.get(a, 0) + 1
                games_added[b] = games_added.get(b, 0) + 1
            elif ra is not None and rb is None:
                if winner is None:
                    worth = ra
                elif winner == b:
                    worth = ra + 400
                else:
                    worth = ra - 400
                new_collected_entries.setdefault(b, []).append(worth)
            elif rb is not None and ra is None:
                if winner is None:
                    worth = rb
                elif winner == a:
                    worth = rb + 400
                else:
                    worth = rb - 400
                new_collected_entries.setdefault(a, []).append(worth)

        for name, s in sum_diff.items():
            st = state[name]
            peak_at_start = start_peaks[name]
            g_count_start = start_games_count[name]

            if peak_at_start is not None and peak_at_start >= top:
                factor = 10
            elif g_count_start < new_until:
                factor = 40
            else:
                factor = 20

            change = round_half_away(s * factor / 1000)
            st["rating"] = st["rating"] + change
            st["games"] = st["games"] + games_added[name]

        for name in sum_diff:
            st = state[name]
            if st["peak"] is None or st["rating"] > st["peak"]:
                st["peak"] = st["rating"]

        for name, worths in new_collected_entries.items():
            state[name]["collected"].extend(worths)

        for name, st in state.items():
            if st["rating"] is None and len(st["collected"]) >= min_games:
                avg = sum(st["collected"]) / len(st["collected"])
                new_rating = math.floor(avg)
                st["rating"] = new_rating
                st["peak"] = new_rating
                st["games"] = len(st["collected"])

        # Decay / inactivity tracking
        # A player "has a rating" at this point (end of period) if rating is not None
        # Only track streak for players who had a rating at the START of this period
        # (since decay counts periods after a player had a rating)
        for name, st in state.items():
            had_rating_at_start = start_ratings[name] is not None
            # also players who just got a rating this period shouldn't count this period as inactive streak start
            just_got_rating = (start_ratings[name] is None and st["rating"] is not None)

            if name in participated:
                st["inactive_streak"] = 0
            else:
                if had_rating_at_start:
                    st["inactive_streak"] += 1
                    streak = st["inactive_streak"]
                    if streak > grace:
                        if st["rating"] > floor:
                            new_r = st["rating"] - decay
                            if new_r < floor:
                                new_r = floor
                            st["rating"] = new_r
                            # decay doesn't raise peak, and rating going down doesn't change peak
                elif just_got_rating:
                    # getting rating happens at end of period; no games played this period in this branch
                    # (if just got rating, they must have participated to collect the game... 
                    # but it could be from a previous accumulation finishing without play this period? No -
                    # collected games only added when they played. So if they just got rating, they participated)
                    st["inactive_streak"] = 0
                # else: still no rating, nothing to decay

    # Build output
    result = []
    for name, st in state.items():
        result.append({
            "name": name,
            "rating": st["rating"],
            "peak": st["peak"],
            "games": st["games"],
        })

    rated_list = [r for r in result if r["rating"] is not None]
    unrated_list = [r for r in result if r["rating"] is None]

    rated_list.sort(key=lambda r: (-r["rating"], r["games"], r["name"]))
    unrated_list.sort(key=lambda r: r["name"])

    return rated_list + unrated_list

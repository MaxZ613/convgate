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
            "unrated_games": [],  # list of worth values for players without rating
            "no_play_count": 0,  # consecutive periods without play, since having a rating
        }

    def round_half_away_from_zero(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        # determine rated games, grouped by pair
        pair_games = {}  # (sorted pair tuple) -> list of game dicts in order
        for g in period:
            a, b = g["a"], g["b"]
            key = tuple(sorted((a, b)))
            pair_games.setdefault(key, []).append(g)

        rated_games = []  # list of games that are rated
        for key, games_list in pair_games.items():
            count = 0
            for g in games_list:
                if g["forfeit"]:
                    continue
                a, b = g["a"], g["b"]
                ra = state[a]["rating"]
                rb = state[b]["rating"]
                if ra is None and rb is None:
                    continue
                if count < pair_limit:
                    rated_games.append(g)
                    count += 1

        # snapshot of ratings/peaks at start of period
        start_rating = {name: state[name]["rating"] for name in state}
        start_peak = {name: state[name]["peak"] for name in state}
        start_games = {name: state[name]["games"] for name in state}

        # track who played (took part) this period
        took_part = set()
        for g in period:
            a, b = g["a"], g["b"]
            if g["forfeit"]:
                # winner counts as played, loser doesn't
                took_part.add(g["winner"])
            else:
                took_part.add(a)
                took_part.add(b)

        # accumulate score differences for rated players
        score_diff = {}  # name -> sum of (score - expected)
        games_increment = {}  # name -> count of rated games added to games

        # accumulate collected games for unrated players
        new_collected = {}  # name -> list of worth values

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
                elif diff_ab < -400:
                    diff_ab = -400
                expected_a = 500 - diff_ab  # 500 + ra - rb capped

                diff_ba = ra - rb
                if diff_ba > 400:
                    diff_ba = 400
                elif diff_ba < -400:
                    diff_ba = -400
                expected_b = 500 - diff_ba

                if winner is None:
                    score_a = 500
                    score_b = 500
                elif winner == a:
                    score_a = 1000
                    score_b = 0
                else:
                    score_a = 0
                    score_b = 1000

                score_diff.setdefault(a, 0)
                score_diff[a] += (score_a - expected_a)
                score_diff.setdefault(b, 0)
                score_diff[b] += (score_b - expected_b)

                games_increment[a] = games_increment.get(a, 0) + 1
                games_increment[b] = games_increment.get(b, 0) + 1

            elif ra is not None and rb is None:
                # b is unrated, a is rated - doesn't change a's rating, not added to a's games
                # b collects: a's rating +400 for win, -400 for loss
                if winner is None:
                    worth = ra  # draw: +0
                elif winner == b:
                    worth = ra + 400
                else:
                    worth = ra - 400
                new_collected.setdefault(b, []).append(worth)

            elif ra is None and rb is not None:
                if winner is None:
                    worth = rb
                elif winner == a:
                    worth = rb + 400
                else:
                    worth = rb - 400
                new_collected.setdefault(a, []).append(worth)
            else:
                # both unrated - shouldn't be in rated_games since we filtered
                pass

        # compute new ratings for players with rating at start of period
        new_ratings = {}
        for name, diff in score_diff.items():
            r = start_rating[name]
            peak_start = start_peak[name]
            g_start = start_games[name]
            if peak_start is not None and peak_start >= top:
                factor = 10
            elif g_start < new_until:
                factor = 40
            else:
                factor = 20
            change = round_half_away_from_zero(diff * factor / 1000)
            new_r = r + change
            new_ratings[name] = new_r

        # apply games increments and new ratings
        for name in state:
            if start_rating[name] is not None:
                if name in new_ratings:
                    state[name]["rating"] = new_ratings[name]
                    state[name]["games"] = start_games[name] + games_increment.get(name, 0)
                # peak update
                if state[name]["rating"] is not None:
                    if state[name]["peak"] is None or state[name]["rating"] > state[name]["peak"]:
                        state[name]["peak"] = state[name]["rating"]

        # add collected games for unrated players
        for name, worths in new_collected.items():
            state[name]["unrated_games"].extend(worths)

        # check for new ratings (min_games reached)
        for name in state:
            if state[name]["rating"] is None:
                collected = state[name]["unrated_games"]
                if len(collected) >= min_games:
                    avg = sum(collected) / len(collected)
                    import math
                    new_rating = math.floor(avg)
                    state[name]["rating"] = new_rating
                    state[name]["peak"] = new_rating
                    state[name]["games"] = len(collected)
                    # unrated_games no longer needed but keep for record (not used again)

        # handle decay for players with a rating who didn't take part
        # need to track consecutive periods without play, counted only for periods
        # after they had a rating (so this period counts if they already had rating
        # at the start of period, i.e., start_rating[name] is not None)
        for name in state:
            if start_rating[name] is not None:
                # this player had rating at start of period, so this period counts
                if name in took_part:
                    state[name]["no_play_count"] = 0
                else:
                    state[name]["no_play_count"] += 1
                    cnt = state[name]["no_play_count"]
                    if cnt > grace:
                        cur = state[name]["rating"]
                        if cur > floor:
                            new_val = cur - decay
                            if new_val < floor:
                                new_val = floor
                            state[name]["rating"] = new_val
                            # peak doesn't rise from decay since it's a decrease
            else:
                # player didn't have rating at start of this period
                # if they get rating during this period (just computed above),
                # their no_play_count tracking starts from next period
                pass

    # build output
    rated_list = []
    unrated_list = []
    for p in players:
        name = p["name"]
        s = state[name]
        if s["rating"] is not None:
            rated_list.append({
                "name": name,
                "rating": s["rating"],
                "peak": s["peak"],
                "games": s["games"],
            })
        else:
            unrated_list.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(s["unrated_games"]),
            })

    rated_list.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated_list.sort(key=lambda x: x["name"])

    return rated_list + unrated_list

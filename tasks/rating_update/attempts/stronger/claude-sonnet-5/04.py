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
            "collected": [],  # worths collected while unrated
            "absent_streak": 0,  # periods not participated in a row, counted only after having a rating
        }

    def round_half_away(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        # determine rated games per pair, respecting pair_limit and start-of-period ratings
        pair_count = {}
        rated_games = []  # (a, b, winner, forfeit)
        participated = set()  # players who played at least one game (per rules) this period

        # First pass: determine participation (any game counts, rated or not; forfeit winner counts, loser doesn't)
        for g in period:
            a, b, winner, forfeit = g["a"], g["b"], g["winner"], g["forfeit"]
            if forfeit:
                # only winner participated
                participated.add(winner)
            else:
                participated.add(a)
                participated.add(b)

        # Determine rated games
        start_rating = {name: state[name]["rating"] for name in state}

        for g in period:
            a, b, winner, forfeit = g["a"], g["b"], g["winner"], g["forfeit"]
            if forfeit:
                continue
            ra = start_rating[a]
            rb = start_rating[b]
            if ra is None and rb is None:
                continue
            key = tuple(sorted((a, b)))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append((a, b, winner))

        # Group rated games by player for rated-rated computation
        # For rated players: accumulate sum of (score - expected) for games against rated opponents
        # Track also which games count towards "games" (rated games against rated opponent)
        score_diff = {name: 0 for name in state if state[name]["rating"] is not None}
        games_increment = {name: 0 for name in state if state[name]["rating"] is not None}

        # For unrated players: collect worths based on games against rated opponents
        new_collected = {name: [] for name in state if state[name]["rating"] is None}

        for a, b, winner in rated_games:
            ra = start_rating[a]
            rb = start_rating[b]

            if ra is not None and rb is not None:
                # both rated
                diff_ab = rb - ra
                if diff_ab > 400:
                    diff_ab = 400
                elif diff_ab < -400:
                    diff_ab = -400
                expected_a = 500 - diff_ab  # 500 + ra - rb capped appropriately
                # actually expected = 500 + rating - opponent_rating, capped diff at 400
                diff_for_a = ra - rb
                if diff_for_a > 400:
                    diff_for_a = 400
                elif diff_for_a < -400:
                    diff_for_a = -400
                expected_a = 500 + diff_for_a

                diff_for_b = rb - ra
                if diff_for_b > 400:
                    diff_for_b = 400
                elif diff_for_b < -400:
                    diff_for_b = -400
                expected_b = 500 + diff_for_b

                if winner is None:
                    score_a = 500
                    score_b = 500
                elif winner == a:
                    score_a = 1000
                    score_b = 0
                else:
                    score_a = 0
                    score_b = 1000

                score_diff[a] += (score_a - expected_a)
                score_diff[b] += (score_b - expected_b)
                games_increment[a] += 1
                games_increment[b] += 1

            elif ra is not None and rb is None:
                # a rated, b unrated: doesn't change a's rating, not added to a's games
                # collect worth for b
                if winner is None:
                    worth = ra
                elif winner == b:
                    worth = ra + 400
                else:
                    worth = ra - 400
                new_collected[b].append(worth)

            elif rb is not None and ra is None:
                if winner is None:
                    worth = rb
                elif winner == a:
                    worth = rb + 400
                else:
                    worth = rb - 400
                new_collected[a].append(worth)
            else:
                pass  # both unrated, not rated game (shouldn't reach here since excluded)

        # Apply rating updates for rated players
        peak_start = {name: state[name]["peak"] for name in state}

        new_ratings = {}
        for name, st in state.items():
            if st["rating"] is None:
                continue
            r = st["rating"]
            sd = score_diff.get(name, 0)
            if name in score_diff and games_increment.get(name, 0) > 0 or sd != 0:
                pass
            # determine factor based on peak at start of period
            pk = st["peak"]
            if pk is not None and pk >= top:
                factor = 10
            elif st["games"] < new_until:
                factor = 40
            else:
                factor = 20

            if sd != 0:
                change = round_half_away(sd * factor / 1000)
            else:
                change = 0
            new_r = r + change
            new_ratings[name] = new_r

        # Apply unrated collection
        for name, worths in new_collected.items():
            if worths:
                state[name]["collected"].extend(worths)

        # Check for players reaching min_games this period (become rated at end)
        newly_rated = {}
        for name, st in state.items():
            if st["rating"] is None:
                if len(st["collected"]) >= min_games:
                    avg = sum(st["collected"]) / len(st["collected"])
                    import math
                    new_rating = math.floor(avg)
                    newly_rated[name] = new_rating

        # Handle decay for rated players not participating
        # First, update games count and ratings for already-rated players (not newly rated this period)
        for name, st in state.items():
            if st["rating"] is None:
                continue
            # update rating
            if name in new_ratings:
                st["rating"] = new_ratings[name]
            st["games"] += games_increment.get(name, 0)
            # update peak
            if st["peak"] is None or st["rating"] > st["peak"]:
                st["peak"] = st["rating"]

            # participation / decay tracking
            if name in participated:
                st["absent_streak"] = 0
            else:
                st["absent_streak"] += 1
                if st["absent_streak"] > grace:
                    if st["rating"] > floor:
                        st["rating"] = max(floor, st["rating"] - decay)
                        # peak doesn't rise from decay since it's a decrease; no change needed

        # Now apply newly rated players (those who just crossed min_games this period)
        for name, new_rating in newly_rated.items():
            st = state[name]
            st["rating"] = new_rating
            st["peak"] = new_rating
            st["games"] = len(st["collected"])
            st["collected"] = []
            st["absent_streak"] = 0  # they just played, participated by definition since they collected games

    # Build output
    rated_list = []
    unrated_list = []
    for name, st in state.items():
        if st["rating"] is not None:
            rated_list.append({
                "name": name,
                "rating": st["rating"],
                "peak": st["peak"],
                "games": st["games"],
            })
        else:
            unrated_list.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(st["collected"]),
            })

    rated_list.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated_list.sort(key=lambda x: x["name"])

    return rated_list + unrated_list

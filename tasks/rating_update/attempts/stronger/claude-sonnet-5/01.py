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
            "last_active": None,  # index of last period with activity (0-based), None if never
        }

    def round_half_away(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for pidx, period in enumerate(periods):
        # determine rated games: group by unordered pair, in order, first pair_limit non-forfeit are rated
        pair_count = {}
        rated_games = []
        played_in_period = set()  # names that took part (played at least one game, rated or not)

        for g in period:
            a, b, winner, forfeit = g["a"], g["b"], g["winner"], g["forfeit"]
            # participation
            if forfeit:
                # counts as played for winner, not loser
                played_in_period.add(winner)
            else:
                played_in_period.add(a)
                played_in_period.add(b)

            if forfeit:
                continue
            # check if both have no rating at start of period
            ra = state[a]["rating"]
            rb = state[b]["rating"]
            if ra is None and rb is None:
                continue
            key = frozenset((a, b))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append(g)

        # Now process rated games using ratings at start of period
        # For rated players: accumulate sum of (score - expected) * nothing yet, and games count
        delta_sum = {}  # name -> sum of (score-expected)
        games_added = {}  # name -> count of games to add to games (only games vs rated opponent)
        # For unrated players: collect worth values based on opponent rating at start of period
        new_collected = {}  # name -> list of worths to append

        start_ratings = {name: st["rating"] for name, st in state.items()}
        start_peaks = {name: st["peak"] for name, st in state.items()}
        start_games = {name: st["games"] for name, st in state.items()}

        for g in rated_games:
            a, b, winner = g["a"], g["b"], g["winner"]
            ra = start_ratings[a]
            rb = start_ratings[b]

            if ra is not None and rb is not None:
                # both rated
                if winner is None:
                    sa, sb = 500, 500
                elif winner == a:
                    sa, sb = 1000, 0
                else:
                    sa, sb = 0, 1000

                diff_ab = rb - ra
                if diff_ab > 400:
                    diff_ab = 400
                elif diff_ab < -400:
                    diff_ab = -400
                exp_a = 500 + diff_ab  # wait need expected score for a: 500 + ra - rb, clipped
                # recompute properly
                diff = ra - rb
                if diff > 400:
                    diff = 400
                elif diff < -400:
                    diff = -400
                exp_a = 500 + diff
                exp_b = 500 - diff

                delta_sum[a] = delta_sum.get(a, 0) + (sa - exp_a)
                delta_sum[b] = delta_sum.get(b, 0) + (sb - exp_b)
                games_added[a] = games_added.get(a, 0) + 1
                games_added[b] = games_added.get(b, 0) + 1
            else:
                # one has rating, other doesn't
                if ra is not None:
                    rated_name, rated_r = a, ra
                    unrated_name = b
                else:
                    rated_name, rated_r = b, rb
                    unrated_name = a

                if winner is None:
                    worth = rated_r
                elif winner == unrated_name:
                    worth = rated_r + 400
                else:
                    worth = rated_r - 400

                new_collected.setdefault(unrated_name, []).append(worth)
                # rated player's rating doesn't change and not added to games

        # Apply collected games to unrated players' pending lists
        for name, worths in new_collected.items():
            state[name]["collected"].extend(worths)

        # Compute new ratings for players who had a rating at start of period
        new_rating_updates = {}
        for name, st in state.items():
            if start_ratings[name] is not None and name in delta_sum:
                r = start_ratings[name]
                g_count = start_games[name]
                peak = start_peaks[name]
                # determine factor
                if peak is not None and peak >= top:
                    factor = 10
                elif g_count < new_until:
                    factor = 40
                else:
                    factor = 20

                change = delta_sum[name] * factor / 1000.0
                change_rounded = round_half_away(change)
                new_r = r + change_rounded
                new_g = g_count + games_added.get(name, 0)
                new_rating_updates[name] = (new_r, new_g)

        # Check for players reaching min_games this period (unrated players)
        newly_rated = {}
        for name, st in state.items():
            if st["rating"] is None and len(st["collected"]) >= min_games:
                avg = sum(st["collected"]) / len(st["collected"])
                new_r = int(avg // 1) if avg >= 0 else -(int((-avg) // 1) + (1 if (-avg) % 1 != 0 else 0))
                # rounding down (floor)
                import math
                new_r = math.floor(avg)
                newly_rated[name] = new_r

        # Apply updates: first apply rating changes for already-rated players
        for name, (new_r, new_g) in new_rating_updates.items():
            st = state[name]
            st["rating"] = new_r
            st["games"] = new_g
            if st["peak"] is None or new_r > st["peak"]:
                st["peak"] = new_r

        # Apply newly rated players
        for name, new_r in newly_rated.items():
            st = state[name]
            st["rating"] = new_r
            st["peak"] = new_r
            st["games"] = len(st["collected"])
            st["collected"] = []

        # Update last_active / handle decay
        # A player "takes part" if in played_in_period
        for name, st in state.items():
            if name in played_in_period:
                st["last_active"] = pidx
            # decay handling done below based on rating existing at this point (after update)
            # We need rating to have existed (not None) during the counting of grace periods
            # last_active tracks period index of last participation among periods where they had rating or not?
            # Per spec: "Periods before the first one in periods, and those before a player had a rating, are not counted."

        # Now handle decay: for players with a rating (after this period's update) who did not play this period
        for name, st in state.items():
            if st["rating"] is None:
                continue
            if name in played_in_period:
                continue
            # didn't play this period; need to check how many consecutive periods (counting from when rating existed)
            # we need to track a counter of consecutive non-participation periods since rating existed
            pass

        # To handle decay properly, track per-player a counter: periods_inactive since last activity (only counting periods after rating existed)
        # We'll maintain this as part of state across periods instead of recomputing from last_active.

    # The above loop structure needs a persistent inactivity counter. Let's redo with proper state tracking.
    return _solve_full(data)


def _solve_full(data):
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
            "inactive_streak": 0,  # consecutive periods without participation, counted only while rated
        }

    def round_half_away(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        pair_count = {}
        rated_games = []
        played_in_period = set()

        for g in period:
            a, b, winner, forfeit = g["a"], g["b"], g["winner"], g["forfeit"]
            if forfeit:
                played_in_period.add(winner)
            else:
                played_in_period.add(a)
                played_in_period.add(b)

            if forfeit:
                continue
            ra = state[a]["rating"]
            rb = state[b]["rating"]
            if ra is None and rb is None:
                continue
            key = frozenset((a, b))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append(g)

        start_ratings = {name: st["rating"] for name, st in state.items()}
        start_peaks = {name: st["peak"] for name, st in state.items()}
        start_games = {name: st["games"] for name, st in state.items()}

        delta_sum = {}
        games_added = {}
        new_collected = {}

        for g in rated_games:
            a, b, winner = g["a"], g["b"], g["winner"]
            ra = start_ratings[a]
            rb = start_ratings[b]

            if ra is not None and rb is not None:
                if winner is None:
                    sa, sb = 500, 500
                elif winner == a:
                    sa, sb = 1000, 0
                else:
                    sa, sb = 0, 1000

                diff = ra - rb
                if diff > 400:
                    diff = 400
                elif diff < -400:
                    diff = -400
                exp_a = 500 + diff
                exp_b = 500 - diff

                delta_sum[a] = delta_sum.get(a, 0) + (sa - exp_a)
                delta_sum[b] = delta_sum.get(b, 0) + (sb - exp_b)
                games_added[a] = games_added.get(a, 0) + 1
                games_added[b] = games_added.get(b, 0) + 1
            else:
                if ra is not None:
                    rated_name, rated_r, unrated_name = a, ra, b
                else:
                    rated_name, rated_r, unrated_name = b, rb, a

                if winner is None:
                    worth = rated_r
                elif winner == unrated_name:
                    worth = rated_r + 400
                else:
                    worth = rated_r - 400

                new_collected.setdefault(unrated_name, []).append(worth)

        for name, worths in new_collected.items():
            state[name]["collected"].extend(worths)

        new_rating_updates = {}
        for name in state:
            if start_ratings[name] is not None and name in delta_sum:
                r = start_ratings[name]
                g_count = start_games[name]
                peak = start_peaks[name]
                if peak is not None and peak >= top:
                    factor = 10
                elif g_count < new_until:
                    factor = 40
                else:
                    factor = 20

                change = delta_sum[name] * factor / 1000.0
                change_rounded = round_half_away(change)
                new_r = r + change_rounded
                new_g = g_count + games_added.get(name, 0)
                new_rating_updates[name] = (new_r, new_g)

        newly_rated = {}
        for name, st in state.items():
            if st["rating"] is None and len(st["collected"]) >= min_games:
                avg = sum(st["collected"]) / len(st["collected"])
                new_r = math.floor(avg)
                newly_rated[name] = new_r

        for name, (new_r, new_g) in new_rating_updates.items():
            st = state[name]
            st["rating"] = new_r
            st["games"] = new_g
            if st["peak"] is None or new_r > st["peak"]:
                st["peak"] = new_r

        for name, new_r in newly_rated.items():
            st = state[name]
            st["rating"] = new_r
            st["peak"] = new_r
            st["games"] = len(st["collected"])
            st["collected"] = []

        # Decay handling: for every player who had a rating at the START of this period
        # (i.e., before any update this period) or became rated this period... 
        # Per spec, periods before a player had a rating are not counted.
        # A player who just became rated this period: this period counts as their first period with rating,
        # and if they didn't play (impossible since they needed games to become rated, but let's be safe)
        for name, st in state.items():
            had_rating_before = start_ratings[name] is not None
            has_rating_now = st["rating"] is not None
            if not has_rating_now:
                continue
            played = name in played_in_period
            if not had_rating_before:
                # became rated this period due to games - they definitely played this period
                st["inactive_streak"] = 0
                continue
            if played:
                st["inactive_streak"] = 0
            else:
                st["inactive_streak"] += 1
                if st["inactive_streak"] > grace:
                    if st["rating"] > floor:
                        st["rating"] = max(floor, st["rating"] - decay)
                    # peak doesn't change from decay (decay only decreases, peak tracks highest)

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


def solve(data):
    return _solve_full(data)

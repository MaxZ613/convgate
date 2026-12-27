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
            "last_active": -1,  # index of last period with activity (participation), -1 = none since start
            "had_rating_since": None,  # period index from which rating counted for grace purposes
        }
        if p["rating"] is not None:
            state[p["name"]]["had_rating_since"] = -1  # had rating before period 0

    def round_half_away(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for pidx, period in enumerate(periods):
        # determine rated games: group by unordered pair, in order, first pair_limit non-forfeit rated
        pair_count = {}
        rated_games = []  # (a, b, winner, forfeit)
        participated = set()

        # first pass: filter forfeits and both-unrated, respecting pair_limit
        for g in period:
            a, b, winner, forfeit = g["a"], g["b"], g["winner"], g["forfeit"]
            # participation
            if forfeit:
                participated.add(winner)
            else:
                participated.add(a)
                participated.add(b)

            if forfeit:
                continue
            ra = state[a]["rating"]
            rb = state[b]["rating"]
            if ra is None and rb is None:
                continue
            key = tuple(sorted((a, b)))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append((a, b, winner))

        # Now process rated games using ratings at start of period (already fixed, since we use state before updates)
        start_ratings = {name: state[name]["rating"] for name in state}
        start_peaks = {name: state[name]["peak"] for name in state}
        start_games = {name: state[name]["games"] for name in state}

        score_sum = {}  # name -> sum of (score - expected) for games vs rated opponents
        games_increment = {}  # name -> count of games added to 'games' (rated vs rated opponent)
        new_games_for_unrated = {}  # name -> list of worth

        for a, b, winner in rated_games:
            ra = start_ratings[a]
            rb = start_ratings[b]
            if ra is None and rb is None:
                continue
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
                exp_a = 500 + (-diff_ab)  # 500 + ra - rb, clipped
                # let's redo properly: expected = 500 + own rating - opp rating, clipped diff to [-400,400]
                diff_for_a = ra - rb
                if diff_for_a > 400:
                    diff_for_a = 400
                elif diff_for_a < -400:
                    diff_for_a = -400
                exp_a = 500 + diff_for_a

                diff_for_b = rb - ra
                if diff_for_b > 400:
                    diff_for_b = 400
                elif diff_for_b < -400:
                    diff_for_b = -400
                exp_b = 500 + diff_for_b

                score_sum[a] = score_sum.get(a, 0) + (sa - exp_a)
                score_sum[b] = score_sum.get(b, 0) + (sb - exp_b)
                games_increment[a] = games_increment.get(a, 0) + 1
                games_increment[b] = games_increment.get(b, 0) + 1
            else:
                # one rated, one not
                if ra is not None:
                    rated_player, rated_rating = a, ra
                    unrated_player = b
                    rated_is_a = True
                else:
                    rated_player, rated_rating = b, rb
                    unrated_player = a
                    rated_is_a = False

                # unrated player's game worth: opponent's rating +400 for win, -400 for loss, (draw?)
                # spec only mentions win/loss; draws not explicitly given formula but let's assume 0 bonus for draw
                if winner is None:
                    worth = rated_rating  # draw - no bonus/penalty mentioned, assume +0
                elif winner == unrated_player:
                    worth = rated_rating + 400
                else:
                    worth = rated_rating - 400

                new_games_for_unrated.setdefault(unrated_player, []).append(worth)
                # rated player's rating doesn't change from this game, and it's not added to games

        # Apply rating changes for rated players
        new_ratings = {}
        for name in state:
            if start_ratings[name] is None:
                continue
            delta = 0
            if name in score_sum:
                # determine factor
                peak = start_peaks[name]
                g = start_games[name]
                if peak is not None and peak >= top:
                    factor = 10
                elif g < new_until:
                    factor = 40
                else:
                    factor = 20
                raw = score_sum[name] * factor / 1000
                delta = round_half_away(raw)
            new_ratings[name] = start_ratings[name] + delta

        # Handle decay for players with rating who didn't participate
        for name in state:
            s = state[name]
            if start_ratings[name] is None:
                continue
            if name in participated:
                s["last_active"] = pidx
            else:
                # check grace/decay
                # last_active is period index of last participation, or -1 if none since having rating / since periods start
                # count periods since last_active, not counting periods before period 0 or before had rating
                since = pidx - s["last_active"] - 1  # number of periods strictly between, i.e. periods missed so far including this one minus...
                # We need: periods after the first `grace` of the row lose decay.
                # Let's compute the run length including current period as a "miss"
                miss_count = pidx - s["last_active"]  # number of consecutive periods not participated, ending at pidx, counting from last_active+1 to pidx
                if miss_count > grace:
                    cur = new_ratings[name]
                    if cur > floor:
                        cur2 = cur - decay
                        if cur2 < floor:
                            cur2 = floor
                        new_ratings[name] = cur2

        # update games counts and ratings
        for name in state:
            if start_ratings[name] is not None:
                s = state[name]
                s["rating"] = new_ratings[name]
                if name in games_increment:
                    s["games"] = s["games"] + games_increment[name]
                if s["peak"] is None or s["rating"] > s["peak"]:
                    s["peak"] = s["rating"]

        # handle unrated players' collected games and possible promotion
        for name, worths in new_games_for_unrated.items():
            s = state[name]
            s["collected"].extend(worths)

        for name in state:
            s = state[name]
            if s["rating"] is None and len(s["collected"]) >= min_games:
                avg = sum(s["collected"]) / len(s["collected"])
                rating = int(avg // 1) if avg >= 0 else -(-avg // 1)
                # floor division towards negative infinity issues; use math.floor
                import math
                rating = math.floor(avg)
                s["rating"] = rating
                s["peak"] = rating
                s["games"] = len(s["collected"])
                s["last_active"] = pidx  # just got rating, consider active this period
                s["collected"] = []

    # Build output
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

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

    # state per player
    state = {}
    for p in players_in:
        state[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": [],  # worths of collected games for unrated players
            "no_play_streak": 0,  # consecutive periods without participation, counted only after rating established
        }

    def clamp_diff(d):
        if d > 400:
            return 400
        if d < -400:
            return -400
        return d

    def round_half_away(x):
        import math
        if x >= 0:
            return math.floor(x + 0.5)
        else:
            return -math.floor(-x + 0.5)

    for period in periods:
        # Step 1: filter rated games per pair, respecting pair_limit and other rules
        pair_counts = {}
        rated_games = []  # list of (a,b,winner,forfeit)
        participated = set()

        for g in period:
            a = g["a"]
            b = g["b"]
            winner = g["winner"]
            forfeit = g["forfeit"]

            # participation
            if forfeit:
                # counts as played for winner only
                participated.add(winner)
            else:
                participated.add(a)
                participated.add(b)

            if forfeit:
                continue  # not rated

            sa = state[a]
            sb = state[b]
            if sa["rating"] is None and sb["rating"] is None:
                continue  # not rated

            key = tuple(sorted((a, b)))
            cnt = pair_counts.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_counts[key] = cnt + 1

            rated_games.append((a, b, winner))

        # Step 2: compute changes based on start-of-period ratings
        start_rating = {name: state[name]["rating"] for name in state}
        start_peak = {name: state[name]["peak"] for name in state}
        start_games = {name: state[name]["games"] for name in state}

        # accumulate score diffs for rated players
        score_diff_sum = {}  # name -> sum of (score - expected)
        games_added = {}  # name -> count of games added to games (only games vs rated opponent)
        collected_new = {name: [] for name in state}  # new collected entries for unrated players, worth

        for (a, b, winner) in rated_games:
            ra = start_rating[a]
            rb = start_rating[b]

            # determine scores
            if winner is None:
                score_a = 500
                score_b = 500
            elif winner == a:
                score_a = 1000
                score_b = 0
            else:
                score_a = 0
                score_b = 1000

            a_rated = ra is not None
            b_rated = rb is not None

            if a_rated and b_rated:
                diff_ab = clamp_diff(ra - rb)
                expected_a = 500 + diff_ab
                expected_b = 500 - diff_ab
                score_diff_sum[a] = score_diff_sum.get(a, 0) + (score_a - expected_a)
                score_diff_sum[b] = score_diff_sum.get(b, 0) + (score_b - expected_b)
                games_added[a] = games_added.get(a, 0) + 1
                games_added[b] = games_added.get(b, 0) + 1
            elif a_rated and not b_rated:
                # b unrated: a's game against unrated opponent doesn't change a's rating, not added to a's games
                # b collects: worth = a's rating + 400 if b won, -400 if b lost, draw -> +0? 
                # "plus 400 for a win and minus 400 for a loss" - draw isn't win or loss
                if winner is None:
                    worth = ra
                elif winner == b:
                    worth = ra + 400
                else:
                    worth = ra - 400
                collected_new[b].append(worth)
            elif b_rated and not a_rated:
                if winner is None:
                    worth = rb
                elif winner == a:
                    worth = rb + 400
                else:
                    worth = rb - 400
                collected_new[a].append(worth)
            else:
                # both unrated - shouldn't happen since excluded above
                pass

        # Step 3: apply rating changes for rated players who had games
        new_rating = dict(start_rating)
        new_peak = dict(start_peak)
        new_games = dict(start_games)

        for name, diffsum in score_diff_sum.items():
            r = start_rating[name]
            pk = start_peak[name]
            is_top = (pk is not None and pk >= top)
            g = start_games[name]
            is_new = (g < new_until) and not is_top
            if is_top:
                factor = 10
            elif is_new:
                factor = 40
            else:
                factor = 20

            change = round_half_away(diffsum * factor / 1000)
            nr = r + change
            new_rating[name] = nr
            if nr > pk:
                new_peak[name] = nr
            new_games[name] = g + games_added.get(name, 0)

        # Step 4: add collected games for unrated players
        for name, worths in collected_new.items():
            if worths:
                state[name]["collected"].extend(worths)

        # Step 5: decay for players with rating who didn't participate
        for name in state:
            if name in participated:
                state[name]["no_play_streak"] = 0
                continue
            # didn't participate this period
            r = new_rating[name]
            if r is None:
                continue
            # only counts if player already had a rating at start of this period (before this period began)
            if start_rating[name] is None:
                continue
            streak = state[name]["no_play_streak"] + 1
            state[name]["no_play_streak"] = streak
            if streak > grace:
                if r > floor:
                    nr = r - decay
                    if nr < floor:
                        nr = floor
                    new_rating[name] = nr
                    # peak doesn't rise from decay since it's a decrease
                    new_games[name] = new_games[name]  # unchanged

        # commit new_rating/new_peak/new_games
        for name in state:
            state[name]["rating"] = new_rating[name]
            state[name]["peak"] = new_peak[name]
            state[name]["games"] = new_games[name]

        # Step 6: check for unrated players who now reach min_games -> get a rating
        for name in state:
            if state[name]["rating"] is None:
                collected = state[name]["collected"]
                if len(collected) >= min_games:
                    avg = sum(collected) / len(collected)
                    import math
                    r = math.floor(avg)
                    state[name]["rating"] = r
                    state[name]["peak"] = r
                    state[name]["games"] = len(collected)
                    state[name]["collected"] = []
                    state[name]["no_play_streak"] = 0

    # Build output
    result = []
    for name, s in state.items():
        result.append({
            "name": name,
            "rating": s["rating"],
            "peak": s["peak"],
            "games": s["games"] if s["rating"] is not None else len(s["collected"]),
        })

    rated = [r for r in result if r["rating"] is not None]
    unrated = [r for r in result if r["rating"] is None]

    rated.sort(key=lambda r: (-r["rating"], r["games"], r["name"]))
    unrated.sort(key=lambda r: r["name"])

    return rated + unrated

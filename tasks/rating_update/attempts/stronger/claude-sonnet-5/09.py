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

    class P:
        pass

    players = {}
    for p in players_in:
        obj = P()
        obj.name = p["name"]
        obj.rating = p["rating"]
        obj.peak = p["peak"]
        obj.games = p["games"]
        # for unrated players, collected games list of worths
        obj.collected = []
        # track periods since last participation, counted only after having rating
        obj.no_play_streak = 0
        players[obj.name] = obj

    def round_half_away_from_zero(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        # determine rated games
        # first, count pair occurrences in order, only among games where not both unrated
        pair_count = {}
        rated_games = []  # list of (a,b,winner,forfeit)
        for g in period:
            a = g["a"]
            b = g["b"]
            winner = g["winner"]
            forfeit = g["forfeit"]
            if forfeit:
                continue
            pa = players[a]
            pb = players[b]
            if pa.rating is None and pb.rating is None:
                continue
            key = tuple(sorted((a, b)))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append((a, b, winner))

        # determine participation (played at least one game, rated or not), forfeit counts for winner not loser
        participated = set()
        for g in period:
            a = g["a"]
            b = g["b"]
            winner = g["winner"]
            forfeit = g["forfeit"]
            if forfeit:
                # winner played, loser didn't
                participated.add(winner)
            else:
                participated.add(a)
                participated.add(b)

        # snapshot ratings at start of period for players with rating
        start_rating = {}
        start_peak = {}
        for name, p in players.items():
            start_rating[name] = p.rating
            start_peak[name] = p.peak

        # for rated players: accumulate sum of (score - expected) over period
        score_diff = {}  # name -> sum
        games_added = {}  # name -> count of games added to games (only games vs rated opponent)
        for name in players:
            score_diff[name] = 0.0
            games_added[name] = 0

        # for unrated players: collect worth per game
        new_collected = {}  # name -> list of worths to add

        for (a, b, winner) in rated_games:
            ra = start_rating[a]
            rb = start_rating[b]
            # both have rating
            if ra is not None and rb is not None:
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
                exp_a = 500 + (-diff_ab)  # expected = 500 + (rating_a - rating_b), clipped
                # wait let's recompute properly below
                # expected score for a = 500 + ra - rb, clipped diff to [-400,400]
                d = ra - rb
                if d > 400:
                    d = 400
                elif d < -400:
                    d = -400
                exp_a = 500 + d

                d2 = rb - ra
                if d2 > 400:
                    d2 = 400
                elif d2 < -400:
                    d2 = -400
                exp_b = 500 + d2

                score_diff[a] += (sa - exp_a)
                score_diff[b] += (sb - exp_b)
                games_added[a] += 1
                games_added[b] += 1
            elif ra is not None and rb is None:
                # b unrated, a rated: doesn't change a's rating or games
                # collect for b: worth = ra +400 if b wins, -400 if b loses, draw -> ra (0)? 
                if winner is None:
                    worth = ra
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
                # both unrated - shouldn't happen since filtered
                pass

        # compute new ratings for players who have rating at start of period
        new_ratings = {}
        for name, p in players.items():
            if start_rating[name] is not None:
                sd = score_diff[name]
                if sd != 0.0:
                    peak_at_start = start_peak[name]
                    games_at_start = p.games
                    if peak_at_start is not None and peak_at_start >= top:
                        factor = 10
                    elif games_at_start < new_until:
                        factor = 40
                    else:
                        factor = 20
                    change = sd * factor / 1000.0
                    change_r = round_half_away_from_zero(change)
                    new_rating_val = start_rating[name] + change_r
                else:
                    new_rating_val = start_rating[name]
                new_ratings[name] = new_rating_val

        # Now apply updates: for rated players, update rating, games, peak
        # also handle decay for players who didn't participate
        for name, p in players.items():
            if start_rating[name] is not None:
                # update games count
                p.games = p.games + games_added[name]
                p.rating = new_ratings[name]
                if p.peak is None or p.rating > p.peak:
                    p.peak = p.rating
                # participation tracking for decay
                if name in participated:
                    p.no_play_streak = 0
                else:
                    p.no_play_streak += 1
                    # apply decay if streak > grace
                    if p.no_play_streak > grace:
                        if p.rating > floor:
                            p.rating = max(floor, p.rating - decay)
            else:
                # unrated player, collect games
                if name in new_collected:
                    p.collected.extend(new_collected[name])
                # check if now qualifies for rating
                if len(p.collected) >= min_games:
                    avg = sum(p.collected) / len(p.collected)
                    rating_val = int(avg // 1) if avg >= 0 else -(-avg // 1)
                    # need floor division rounding down (towards negative infinity) properly
                    import math
                    rating_val = math.floor(avg)
                    p.rating = rating_val
                    p.peak = rating_val
                    p.games = len(p.collected)
                    p.collected = []
                    p.no_play_streak = 0

    # build output
    result = []
    for name, p in players.items():
        result.append({
            "name": p.name,
            "rating": p.rating if p.rating is not None else None,
            "peak": p.peak if p.peak is not None else None,
            "games": p.games if p.rating is not None else len(p.collected)
        })

    rated_list = [r for r in result if r["rating"] is not None]
    unrated_list = [r for r in result if r["rating"] is None]

    rated_list.sort(key=lambda r: (-r["rating"], r["games"], r["name"]))
    unrated_list.sort(key=lambda r: r["name"])

    return rated_list + unrated_list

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
    rating = {}
    peak = {}
    games = {}  # rated games count
    # for unrated players: list of worths collected
    collected = {}

    # tracking for decay: number of periods since took part, with rating
    # "not counted" before first rating - so we start counting from when they get a rating
    missed_streak = {}  # consecutive periods not taken part, counted only after having rating

    names = []
    for p in players_in:
        name = p["name"]
        names.append(name)
        rating[name] = p["rating"]
        peak[name] = p["peak"]
        games[name] = p["games"]
        collected[name] = []
        missed_streak[name] = 0

    def round_half_away_from_zero(x):
        if x >= 0:
            return int(x + 0.5)
        else:
            return -int(-x + 0.5)

    for period in periods:
        # determine rated games
        # first filter forfeits
        # group by unordered pair in order, limit pair_limit of "remaining" games (non-forfeit)
        pair_count = {}
        rated_games = []  # (a, b, winner, forfeit) - but forfeits never rated
        took_part = set()

        for g in period:
            a = g["a"]
            b = g["b"]
            winner = g["winner"]
            forfeit = g["forfeit"]
            # played tracking
            if forfeit:
                # winner played, loser didn't
                took_part.add(winner)
            else:
                took_part.add(a)
                took_part.add(b)

            if forfeit:
                continue
            # check both have no rating
            if rating[a] is None and rating[b] is None:
                continue
            key = (a, b) if a < b else (b, a)
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                continue
            pair_count[key] = cnt + 1
            rated_games.append((a, b, winner))

        # Now process rated games using ratings at start of period
        start_rating = dict(rating)
        start_peak = dict(peak)

        # accumulate score diffs for rated players
        score_diff = {}  # name -> sum of (score - expected)
        rated_game_count = {}  # name -> count of games that count towards games (both have rating)

        # for unrated players, collect games info: opponent rating at start, result
        new_collected_entries = {}  # name -> list of worths to add this period

        for (a, b, winner) in rated_games:
            ra = start_rating[a]
            rb = start_rating[b]
            if ra is None and rb is None:
                continue  # shouldn't happen due to filter above, but safety

            if ra is not None and rb is not None:
                # both rated
                if winner is None:
                    sa, sb = 500, 500
                elif winner == a:
                    sa, sb = 1000, 0
                elif winner == b:
                    sa, sb = 0, 1000
                else:
                    sa, sb = 500, 500  # shouldn't happen

                diff_ab = rb - ra
                if diff_ab > 400:
                    diff_ab = 400
                if diff_ab < -400:
                    diff_ab = -400
                exp_a = 500 + diff_ab  # wait need check formula

                # expected score = 500 + player's rating - opponent's rating, capped diff at 400
                diff_a = ra - rb
                if diff_a > 400:
                    diff_a = 400
                if diff_a < -400:
                    diff_a = -400
                exp_a = 500 + diff_a

                diff_b = rb - ra
                if diff_b > 400:
                    diff_b = 400
                if diff_b < -400:
                    diff_b = -400
                exp_b = 500 + diff_b

                score_diff[a] = score_diff.get(a, 0) + (sa - exp_a)
                score_diff[b] = score_diff.get(b, 0) + (sb - exp_b)

                rated_game_count[a] = rated_game_count.get(a, 0) + 1
                rated_game_count[b] = rated_game_count.get(b, 0) + 1
            else:
                # one rated, one not - doesn't change rated player's rating or games
                # but contributes to unrated player's collected games
                if ra is not None:
                    rated_name = a
                    rated_val = ra
                    unrated_name = b
                    unrated_is_a = False
                else:
                    rated_name = b
                    rated_val = rb
                    unrated_name = a
                    unrated_is_a = True

                # determine result for unrated player
                if winner is None:
                    worth = rated_val
                elif winner == unrated_name:
                    worth = rated_val + 400
                else:
                    worth = rated_val - 400

                new_collected_entries.setdefault(unrated_name, []).append(worth)

        # apply collected entries to unrated players' collected lists
        for name, worths in new_collected_entries.items():
            collected[name].extend(worths)

        # compute factor and new ratings for rated players
        for name in names:
            if start_rating[name] is None:
                continue
            if name not in score_diff:
                continue  # no rated games this period for this player (with contributing diff)
            sd = score_diff[name]
            pk = start_peak[name]
            if pk is not None and pk >= top:
                factor = 10
            elif games[name] < new_until:
                factor = 40
            else:
                factor = 20

            change = round_half_away_from_zero(sd * factor / 1000)
            new_r = start_rating[name] + change
            rating[name] = new_r
            if new_r > peak[name]:
                peak[name] = new_r
            games[name] = games[name] + rated_game_count.get(name, 0)

        # Now handle unrated players reaching min_games at end of this period
        for name in names:
            if rating[name] is not None:
                continue
            if len(collected[name]) >= min_games:
                total = sum(collected[name])
                avg = total / len(collected[name])
                new_rating = total // len(collected[name]) if total >= 0 else -(-total // len(collected[name])) 
                # need floor division (rounded down, i.e. floor, not truncate)
                import math
                new_rating = math.floor(avg)
                rating[name] = new_rating
                peak[name] = new_rating
                games[name] = len(collected[name])
                # collected list conceptually becomes games now; clear? keep for record but not needed
                # once rated, no longer unrated player

        # Decay for players with rating who didn't take part
        for name in names:
            if rating[name] is None:
                continue
            if name in took_part:
                missed_streak[name] = 0
            else:
                missed_streak[name] += 1
                if missed_streak[name] > grace:
                    cur = rating[name]
                    if cur > floor:
                        new_cur = cur - decay
                        if new_cur < floor:
                            new_cur = floor
                        rating[name] = new_cur
                        # peak doesn't change (decay doesn't raise)
                # if <= floor already, or within grace, no change

    # Build output
    result = []
    for name in names:
        r = rating[name]
        pk = peak[name]
        if r is None:
            g = len(collected[name])
        else:
            g = games[name]
        result.append({"name": name, "rating": r, "peak": pk, "games": g})

    rated_list = [p for p in result if p["rating"] is not None]
    unrated_list = [p for p in result if p["rating"] is None]

    rated_list.sort(key=lambda p: (-p["rating"], p["games"], p["name"]))
    unrated_list.sort(key=lambda p: p["name"])

    return rated_list + unrated_list

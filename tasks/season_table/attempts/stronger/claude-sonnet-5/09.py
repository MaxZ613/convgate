def solve(data):
    events = data["events"]
    points_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of results: dict(day, points, place, is_dq)
    player_results = {}

    for ev in events:
        day = ev["day"]
        results = ev["results"]
        # group by place for ties
        place_groups = {}
        for r in results:
            if r["place"] is not None:
                place_groups.setdefault(r["place"], []).append(r["player"])

        # compute points per place group
        for place, players in place_groups.items():
            n = len(players)
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i
                if 0 <= idx < len(points_list):
                    total_pts += points_list[idx]
            shared = total_pts // n
            # apply half season rule
            if day <= half_until:
                shared = -(-shared // 2)  # ceil division for rounding up
            for p in players:
                player_results.setdefault(p, []).append({
                    "day": day,
                    "points": shared,
                    "is_dq": False
                })

        # disqualified players
        for r in results:
            if r["place"] is None:
                p = r["player"]
                player_results.setdefault(p, []).append({
                    "day": day,
                    "points": 0,
                    "is_dq": False,  # placeholder, will fix below
                })

        # redo: need to properly mark DQ separately since above loop added them with is_dq=False
        # let's redo this more carefully
        pass

    # Redo entire computation cleanly
    player_results = {}

    for ev in events:
        day = ev["day"]
        results = ev["results"]
        place_groups = {}
        dq_players = []
        for r in results:
            if r["place"] is None:
                dq_players.append(r["player"])
            else:
                place_groups.setdefault(r["place"], []).append(r["player"])

        for place, players in place_groups.items():
            n = len(players)
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i
                if 0 <= idx < len(points_list):
                    total_pts += points_list[idx]
            shared = total_pts // n
            if day <= half_until:
                shared = -(-shared // 2)
            for p in players:
                player_results.setdefault(p, []).append({
                    "day": day,
                    "points": shared,
                    "is_dq": False,
                    "is_first": (place == 1)
                })

        for p in dq_players:
            player_results.setdefault(p, []).append({
                "day": day,
                "points": 0,
                "is_dq": True,
                "is_first": False
            })

    output = []

    for player, res_list in player_results.items():
        starts = len(res_list)

        # Determine which results count
        dqs = [r for r in res_list if r["is_dq"]]
        non_dqs = [r for r in res_list if not r["is_dq"]]

        num_dq = len(dqs)
        # DQs always count, using up slots in `best`
        remaining_best = best - num_dq

        # sort non_dqs by points desc, then day desc (later day first)
        non_dqs_sorted = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
        # we want points desc, then later day first
        # let's redo sort key properly
        non_dqs_sorted = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
        # this sorts by points desc, then day ascending - but we want later day first for ties
        # need day descending for ties, so negate differently
        
        def sort_key(r):
            return (-r["points"], r["day"])
        
        # For ties in points, later day should count first, meaning when sorting for "best",
        # we want to pick later day first among equal points.
        # So sort by (-points, -day_as_sortable) - but day is a string, can't negate directly.
        # Use a trick: sort by (-points,) first, then for same points sort by day descending.
        
        non_dqs_sorted = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
        # To get later day first for same points, reverse the day comparison
        # Let's do this with two-step stable sort
        non_dqs_sorted = sorted(non_dqs, key=lambda r: r["day"], reverse=True)
        non_dqs_sorted = sorted(non_dqs_sorted, key=lambda r: -r["points"])

        if remaining_best < 0:
            remaining_best = 0

        if remaining_best > 0:
            counted_non_dq = non_dqs_sorted[:remaining_best]
            dropped_non_dq = non_dqs_sorted[remaining_best:]
        else:
            counted_non_dq = []
            dropped_non_dq = non_dqs_sorted[:]

        counted_results = dqs + counted_non_dq
        dropped_results = dropped_non_dq

        season_points = sum(r["points"] for r in counted_results)

        # first places among counted results
        first_places = sum(1 for r in counted_results if r.get("is_first", False) and not r["is_dq"])

        # total points of all results (dropped included)
        total_points_all = sum(r["points"] for r in res_list)

        dropped_days = sorted(r["day"] for r in dropped_results)

        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "_first_places": first_places,
            "_total_points_all": total_points_all,
        })

    # Determine ranking
    ranked_candidates = [p for p in output if p["starts"] >= min_starts]
    unranked_candidates = [p for p in output if p["starts"] < min_starts]

    # sort ranked candidates
    ranked_candidates.sort(key=lambda p: (-p["points"], -p["_first_places"], -p["_total_points_all"], p["player"]))

    # assign ranks with ties
    final_ranked = []
    prev_key = None
    current_rank = 0
    count_at_rank = 0
    for i, p in enumerate(ranked_candidates):
        key = (p["points"], p["_first_places"], p["_total_points_all"])
        if key != prev_key:
            current_rank = i + 1
        p["rank"] = current_rank
        prev_key = key
        final_ranked.append(p)

    # now sort final_ranked by rank, then alphabetical for same rank
    final_ranked.sort(key=lambda p: (p["rank"], p["player"]))

    # unranked sorted alphabetically
    unranked_candidates.sort(key=lambda p: p["player"])
    for p in unranked_candidates:
        p["rank"] = None

    result = []
    for p in final_ranked + unranked_candidates:
        result.append({
            "rank": p["rank"],
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })

    return result

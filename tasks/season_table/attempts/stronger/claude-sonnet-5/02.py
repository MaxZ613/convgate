def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of results: dict(day, points, place_is_first(bool), is_dq)
    player_results = {}

    for ev in events:
        day = ev["day"]
        results = ev["results"]
        # group by place
        place_groups = {}
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                continue
            place_groups.setdefault(place, []).append(player)

        is_early = day <= half_until

        for place, players in place_groups.items():
            n = len(players)
            total_pts = 0
            for i in range(n):
                p = place - 1 + i
                if p < len(points_table):
                    total_pts += points_table[p]
            share = total_pts // n
            event_points = share
            if is_early:
                event_points = -(-event_points // 2)  # ceil div by 2
            is_first = (place == 1)
            for player in players:
                player_results.setdefault(player, []).append({
                    "day": day,
                    "points": event_points,
                    "is_first": is_first,
                    "is_dq": False
                })

        # disqualified players
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                player_results.setdefault(player, []).append({
                    "day": day,
                    "points": 0,
                    "is_first": False,
                    "is_dq": True
                })

    output = []

    for player, results in player_results.items():
        starts = len(results)
        dqs = [r for r in results if r["is_dq"]]
        non_dqs = [r for r in results if not r["is_dq"]]

        num_dqs = len(dqs)
        # all dqs count, using up 'best' slots
        remaining_slots = best - num_dqs

        counted = list(dqs)
        dropped = []

        if remaining_slots > 0:
            # sort non_dqs by points desc, then day desc (later day first)
            sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # need: points desc, then later day first
            sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
            # the sort key: lower sort value first => -points ascending means higher points first (correct)
            # for day: we want later day first among equal points, so we need day descending
            # Let's redo properly
            sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # this sorts by -points ascending (i.e., points descending), then day ascending
            # but we want day descending for ties, so negate differently
            def sort_key(r):
                return (-r["points"], r["day"])
            # to get day descending for ties, we can sort with reverse on day only
            # simplest: sort by day descending first (stable), then by points descending (stable)
            temp = sorted(non_dqs, key=lambda r: r["day"], reverse=True)
            temp = sorted(temp, key=lambda r: r["points"], reverse=True)
            sorted_non_dqs = temp

            counted_non_dqs = sorted_non_dqs[:remaining_slots]
            dropped_non_dqs = sorted_non_dqs[remaining_slots:]
        else:
            counted_non_dqs = []
            dropped_non_dqs = non_dqs

        counted.extend(counted_non_dqs)
        dropped.extend(dropped_non_dqs)

        season_points = sum(r["points"] for r in counted)
        num_firsts = sum(1 for r in counted if r["is_first"])
        total_points_all = sum(r["points"] for r in results)

        dropped_days = sorted(r["day"] for r in dropped)

        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "num_firsts": num_firsts,
            "total_points_all": total_points_all,
        })

    # Ranking
    ranked_candidates = [p for p in output if p["starts"] >= min_starts]
    unranked = [p for p in output if p["starts"] < min_starts]

    # sort ranked_candidates by points desc, num_firsts desc, total_points_all desc, then name for grouping
    ranked_candidates.sort(key=lambda p: (-p["points"], -p["num_firsts"], -p["total_points_all"], p["player"]))

    # assign ranks
    rank_map = {}
    current_rank = 0
    prev_key = None
    for i, p in enumerate(ranked_candidates):
        key = (p["points"], p["num_firsts"], p["total_points_all"])
        if key != prev_key:
            current_rank = i + 1
            prev_key = key
        rank_map[p["player"]] = current_rank

    final_list = []

    # group ranked by rank, then alphabetical within rank
    from collections import defaultdict
    rank_groups = defaultdict(list)
    for p in ranked_candidates:
        rank_groups[rank_map[p["player"]]].append(p)

    sorted_ranks = sorted(rank_groups.keys())
    for r in sorted_ranks:
        group = sorted(rank_groups[r], key=lambda p: p["player"])
        for p in group:
            final_list.append({
                "rank": r,
                "player": p["player"],
                "points": p["points"],
                "starts": p["starts"],
                "dropped": p["dropped"]
            })

    unranked.sort(key=lambda p: p["player"])
    for p in unranked:
        final_list.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })

    return final_list

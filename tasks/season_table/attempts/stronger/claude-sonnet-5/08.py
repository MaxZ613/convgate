def solve(data):
    events = data["events"]
    points_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of dicts {day, points, dq}
    player_results = {}

    for event in events:
        day = event["day"]
        results = event["results"]
        # group by place for tied players
        place_groups = {}
        for r in results:
            place = r["place"]
            player = r["player"]
            if place is None:
                # disqualified
                player_results.setdefault(player, []).append({"day": day, "points": 0, "dq": True})
            else:
                place_groups.setdefault(place, []).append(player)

        for place, players in place_groups.items():
            n = len(players)
            # sum points for places place, place+1, ..., place+n-1
            total = 0
            for i in range(n):
                p = place + i
                if p - 1 < len(points_list):
                    total += points_list[p - 1]
                else:
                    total += 0
            share = total // n
            # half season check
            if day <= half_until:
                share = -(-share // 2)  # round up
            for player in players:
                player_results.setdefault(player, []).append({"day": day, "points": share, "dq": False})

    output = []

    for player, results in player_results.items():
        starts = len(results)
        # separate dq and non-dq
        dqs = [r for r in results if r["dq"]]
        non_dqs = [r for r in results if not r["dq"]]

        num_dqs = len(dqs)
        # dqs always count, using up 'best' slots
        remaining_best = best - num_dqs

        if remaining_best < 0:
            # more dqs than best; all dqs count (even beyond best), no non-dq counts
            counted = list(dqs)
            dropped = list(non_dqs)
        else:
            # select top remaining_best from non_dqs by points desc, then day desc (later day first)
            sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # we want: higher points first; among equal points, later day first
            # sort key: primary -points ascending (so higher points first), secondary day descending
            sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
            # above: -r["points"] ascending means higher points come first (correct)
            # day ascending as secondary - but we want later day first, so need to reverse day
            sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # let's redo properly
            def sort_key(r):
                return (-r["points"], r["day"])
            # for day, we want later day first => use negative-like approach via reverse sorting
            # python strings can't negate; instead sort by points desc first, then day desc
            sorted_non_dqs = sorted(non_dqs, key=lambda r: r["day"], reverse=True)
            sorted_non_dqs = sorted(sorted_non_dqs, key=lambda r: r["points"], reverse=True)
            
            counted_non_dqs = sorted_non_dqs[:remaining_best]
            dropped_non_dqs = sorted_non_dqs[remaining_best:]
            
            counted = list(dqs) + counted_non_dqs
            dropped = dropped_non_dqs

        season_points = sum(r["points"] for r in counted)

        # first places among counted results
        # need to know if a counted result was a "first place" finish
        # a result with points matching place=1 isn't directly tracked; need another approach
        # We need to track original place info too. Let's redo with place tracking.
        
        output.append({
            "player": player,
            "season_points": season_points,
            "starts": starts,
            "dropped_days": sorted(r["day"] for r in dropped),
            "counted": counted,
        })

    # We need first place info - let's recompute with place tracking
    return _solve_with_places(data)


def _solve_with_places(data):
    events = data["events"]
    points_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    player_results = {}

    for event in events:
        day = event["day"]
        results = event["results"]
        place_groups = {}
        for r in results:
            place = r["place"]
            player = r["player"]
            if place is None:
                player_results.setdefault(player, []).append({"day": day, "points": 0, "dq": True, "place": None})
            else:
                place_groups.setdefault(place, []).append(player)

        for place, players in place_groups.items():
            n = len(players)
            total = 0
            for i in range(n):
                p = place + i
                if p - 1 < len(points_list):
                    total += points_list[p - 1]
                else:
                    total += 0
            share = total // n
            if day <= half_until:
                share = -(-share // 2)
            for player in players:
                player_results.setdefault(player, []).append({"day": day, "points": share, "dq": False, "place": place})

    output = []

    for player, results in player_results.items():
        starts = len(results)
        dqs = [r for r in results if r["dq"]]
        non_dqs = [r for r in results if not r["dq"]]

        num_dqs = len(dqs)
        remaining_best = best - num_dqs

        if remaining_best < 0:
            counted = list(dqs)
            dropped = list(non_dqs)
        else:
            sorted_non_dqs = sorted(non_dqs, key=lambda r: r["day"], reverse=True)
            sorted_non_dqs = sorted(sorted_non_dqs, key=lambda r: r["points"], reverse=True)
            
            counted_non_dqs = sorted_non_dqs[:remaining_best]
            dropped_non_dqs = sorted_non_dqs[remaining_best:]
            
            counted = list(dqs) + counted_non_dqs
            dropped = dropped_non_dqs

        season_points = sum(r["points"] for r in counted)
        total_points = sum(r["points"] for r in results)
        first_places = sum(1 for r in counted if r["place"] == 1)

        output.append({
            "player": player,
            "season_points": season_points,
            "starts": starts,
            "dropped_days": sorted(r["day"] for r in dropped),
            "first_places": first_places,
            "total_points": total_points,
        })

    # Ranking
    ranked_candidates = [p for p in output if p["starts"] >= min_starts]
    unranked_candidates = [p for p in output if p["starts"] < min_starts]

    # sort ranked by season_points desc, first_places desc, total_points desc
    ranked_candidates.sort(key=lambda p: (-p["season_points"], -p["first_places"], -p["total_points"]))

    # assign ranks with ties
    final_output = []
    rank = 0
    i = 0
    n = len(ranked_candidates)
    while i < n:
        j = i
        while j < n and (ranked_candidates[j]["season_points"] == ranked_candidates[i]["season_points"] and
                          ranked_candidates[j]["first_places"] == ranked_candidates[i]["first_places"] and
                          ranked_candidates[j]["total_points"] == ranked_candidates[i]["total_points"]):
            j += 1
        # tied group from i to j-1
        current_rank = i + 1
        group = ranked_candidates[i:j]
        group.sort(key=lambda p: p["player"])
        for p in group:
            final_output.append({
                "rank": current_rank,
                "player": p["player"],
                "points": p["season_points"],
                "starts": p["starts"],
                "dropped": p["dropped_days"],
            })
        i = j

    unranked_candidates.sort(key=lambda p: p["player"])
    for p in unranked_candidates:
        final_output.append({
            "rank": None,
            "player": p["player"],
            "points": p["season_points"],
            "starts": p["starts"],
            "dropped": p["dropped_days"],
        })

    return final_output


def solve(data):
    return _solve_with_places(data)

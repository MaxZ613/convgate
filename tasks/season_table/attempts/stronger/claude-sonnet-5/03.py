def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of {day, points, is_dq}
    player_results = {}

    for event in events:
        day = event["day"]
        results = event["results"]

        # group by place among non-dq players
        place_groups = {}
        for r in results:
            player = r["player"]
            place = r["place"]
            if player not in player_results:
                player_results[player] = []
            if place is None:
                player_results[player].append({"day": day, "points": 0, "is_dq": True})
            else:
                place_groups.setdefault(place, []).append(player)

        for place, players in place_groups.items():
            n = len(players)
            total_points = 0
            for i in range(n):
                idx = place - 1 + i
                if idx < len(points_table):
                    total_points += points_table[idx]
                else:
                    total_points += 0
            share = total_points // n
            # half season check
            if day <= half_until:
                share = -(-share // 2)  # ceil division
            for p in players:
                player_results[p].append({"day": day, "points": share, "is_dq": False})

    output = []

    for player, results in player_results.items():
        starts = len(results)

        # separate dq and non-dq
        dq_results = [r for r in results if r["is_dq"]]
        non_dq_results = [r for r in results if not r["is_dq"]]

        num_dq = len(dq_results)

        # all dq results count, using up slots in "best"
        remaining_best = best - num_dq

        counted = list(dq_results)  # dq always counted
        dropped = []

        if remaining_best > 0:
            # sort non_dq by points desc, then day desc (later day first)
            sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # we need points desc, then later day first
            sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]))
            # day ascending won't give "later day first" when points equal; need day descending for ties
            # let's redo: sort by (-points, -day) using day as string comparable, need reverse logic
            # since day is YYYY-MM-DD string, larger string = later day
            sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # the above isn't right either. Let's do it properly with a tuple that sorts correctly ascending.
            sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], [-ord(c) for c in r["day"]]))
            # simpler: sort by points desc primary, day desc secondary
            sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]), reverse=False)
            # Let's just do two-step stable sort
            sorted_non_dq = sorted(non_dq_results, key=lambda r: r["day"], reverse=True)
            sorted_non_dq = sorted(sorted_non_dq, key=lambda r: r["points"], reverse=True)

            counted_non_dq = sorted_non_dq[:remaining_best]
            dropped_non_dq = sorted_non_dq[remaining_best:]
        else:
            counted_non_dq = []
            dropped_non_dq = non_dq_results

        counted.extend(counted_non_dq)
        dropped.extend(dropped_non_dq)

        season_points = sum(r["points"] for r in counted)

        # first places among counted results
        # a result counts as first place if the player's place was 1 (shared first place counts)
        # we need to track place info too - let's recompute by storing place in results
        
        dropped_days = sorted([r["day"] for r in dropped])

        output.append({
            "player": player,
            "season_points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "counted": counted,
        })

    # Now we need first-place counts and total points (all results including dropped)
    # We need to re-derive first place info - let's redo with place stored

    return _finalize(data, player_results, output, min_starts)


def _finalize(data, player_results, output, min_starts):
    # recompute properly including place tracking for first-place tie-break
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]

    player_data = {}

    for event in events:
        day = event["day"]
        results = event["results"]

        place_groups = {}
        for r in results:
            player = r["player"]
            place = r["place"]
            if player not in player_data:
                player_data[player] = []
            if place is None:
                player_data[player].append({"day": day, "points": 0, "is_dq": True, "place": None})
            else:
                place_groups.setdefault(place, []).append(player)

        for place, players in place_groups.items():
            n = len(players)
            total_points = 0
            for i in range(n):
                idx = place - 1 + i
                if idx < len(points_table):
                    total_points += points_table[idx]
            share = total_points // n
            if day <= half_until:
                share = -(-share // 2)
            for p in players:
                player_data[p].append({"day": day, "points": share, "is_dq": False, "place": place})

    final_list = []

    for player, results in player_data.items():
        starts = len(results)
        total_points_all = sum(r["points"] for r in results)

        dq_results = [r for r in results if r["is_dq"]]
        non_dq_results = [r for r in results if not r["is_dq"]]

        num_dq = len(dq_results)
        remaining_best = best - num_dq

        counted = list(dq_results)
        dropped = []

        if remaining_best > 0:
            sorted_non_dq = sorted(non_dq_results, key=lambda r: r["day"], reverse=True)
            sorted_non_dq = sorted(sorted_non_dq, key=lambda r: r["points"], reverse=True)

            counted_non_dq = sorted_non_dq[:remaining_best]
            dropped_non_dq = sorted_non_dq[remaining_best:]
        else:
            counted_non_dq = []
            dropped_non_dq = non_dq_results

        counted.extend(counted_non_dq)
        dropped.extend(dropped_non_dq)

        season_points = sum(r["points"] for r in counted)
        first_places = sum(1 for r in counted if r["place"] == 1)

        dropped_days = sorted([r["day"] for r in dropped])

        final_list.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_points_all": total_points_all,
        })

    # Determine ranking
    rankable = [p for p in final_list if p["starts"] >= min_starts]
    not_rankable = [p for p in final_list if p["starts"] < min_starts]

    rankable.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_points_all"], p["player"]))

    # assign ranks with ties
    ranks = {}
    current_rank = 0
    prev_key = None
    for i, p in enumerate(rankable):
        key = (p["points"], p["first_places"], p["total_points_all"])
        if key != prev_key:
            current_rank = i + 1
        ranks[p["player"]] = current_rank
        prev_key = key

    result_output = []
    for p in rankable:
        result_output.append({
            "rank": ranks[p["player"]],
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"],
        })

    not_rankable.sort(key=lambda p: p["player"])
    for p in not_rankable:
        result_output.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"],
        })

    return result_output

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
        # group by place for tied players
        place_groups = {}
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                continue
            place_groups.setdefault(place, []).append(player)

        for place, players in place_groups.items():
            n = len(players)
            # sum points for places place, place+1, ..., place+n-1
            total = 0
            for i in range(n):
                p = place + i
                if p <= len(points_table):
                    total += points_table[p - 1]
            share = total // n
            is_early = day <= half_until
            if is_early:
                share = -(-share // 2)  # ceil division for round up
            for player in players:
                player_results.setdefault(player, []).append({
                    "day": day,
                    "points": share,
                    "is_dq": False
                })

        # handle DQ'd players
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                player_results.setdefault(player, []).append({
                    "day": day,
                    "points": 0,
                    "is_dq": True
                })

    output = []

    for player, results in player_results.items():
        starts = len(results)

        dqs = [r for r in results if r["is_dq"]]
        non_dqs = [r for r in results if not r["is_dq"]]

        num_dqs = len(dqs)
        # DQs always count, using up slots in `best`
        remaining_best = best - num_dqs

        if remaining_best < 0:
            remaining_best = 0
            # more DQs than best, but DQs still all count
            # best is fully used by DQs, no room for non-dq results
            # but the problem says "even if a player has more than best DQs"
            # so all DQs count regardless

        # sort non_dqs by points desc, then by day desc (later day first)
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
        # we need points desc, then day desc for ties
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
        # the above sorts by -points asc (so points desc), then day asc
        # but we want day desc among same points, so negate differently
        
        # Let's redo this properly:
        # sort key: primary = -points (ascending means highest points first)
        # secondary = reverse day (so later day comes first)
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
        # this isn't right either, let's just do it explicitly
        
        def sort_key(r):
            return (-r["points"], r["day"])
        
        # We want highest points first; for same points, later day first
        # sorted ascending by (-points) gives highest points first - correct
        # for same points (-points equal), we want day descending
        # so secondary key should make later days come first when sorted ascending
        # that means we need -day somehow, but day is a string
        
        # Convert day to sortable negative by using reverse logic in a tuple with custom comparison
        from functools import cmp_to_key
        
        def compare(r1, r2):
            if r1["points"] != r2["points"]:
                return r2["points"] - r1["points"]  # higher points first
            # same points, later day first
            if r1["day"] > r2["day"]:
                return -1
            elif r1["day"] < r2["day"]:
                return 1
            else:
                return 0
        
        sorted_non_dqs = sorted(non_dqs, key=cmp_to_key(compare))
        
        counting_non_dqs = sorted_non_dqs[:remaining_best]
        dropped_non_dqs = sorted_non_dqs[remaining_best:]

        counting_results = dqs + counting_non_dqs
        dropped_results = dropped_non_dqs

        season_points = sum(r["points"] for r in counting_results)

        # first places among counting results
        # a "first place" result - need to check if it was place 1 in its event
        # but we don't have place info here, just points. We need to track place too.
        
        all_points_sum = sum(r["points"] for r in results)

        dropped_days = sorted(r["day"] for r in dropped_results)

        output.append({
            "player": player,
            "season_points": season_points,
            "starts": starts,
            "dropped_days": dropped_days,
            "counting_results": counting_results,
            "all_points_sum": all_points_sum,
        })

    # We need first place count - let's redo with place tracking
    return _solve_with_places(data)


def _solve_with_places(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    player_results = {}

    for event in events:
        day = event["day"]
        results = event["results"]
        place_groups = {}
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                continue
            place_groups.setdefault(place, []).append(player)

        for place, players in place_groups.items():
            n = len(players)
            total = 0
            for i in range(n):
                p = place + i
                if p <= len(points_table):
                    total += points_table[p - 1]
            share = total // n
            is_early = day <= half_until
            if is_early:
                share = -(-share // 2)
            for player in players:
                player_results.setdefault(player, []).append({
                    "day": day,
                    "points": share,
                    "is_dq": False,
                    "place": place
                })

        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                player_results.setdefault(player, []).append({
                    "day": day,
                    "points": 0,
                    "is_dq": True,
                    "place": None
                })

    from functools import cmp_to_key

    output = []

    for player, results in player_results.items():
        starts = len(results)

        dqs = [r for r in results if r["is_dq"]]
        non_dqs = [r for r in results if not r["is_dq"]]

        num_dqs = len(dqs)
        remaining_best = best - num_dqs
        if remaining_best < 0:
            remaining_best = 0

        def compare(r1, r2):
            if r1["points"] != r2["points"]:
                return r2["points"] - r1["points"]
            if r1["day"] > r2["day"]:
                return -1
            elif r1["day"] < r2["day"]:
                return 1
            else:
                return 0

        sorted_non_dqs = sorted(non_dqs, key=cmp_to_key(compare))

        counting_non_dqs = sorted_non_dqs[:remaining_best]
        dropped_non_dqs = sorted_non_dqs[remaining_best:]

        counting_results = dqs + counting_non_dqs
        dropped_results = dropped_non_dqs

        season_points = sum(r["points"] for r in counting_results)
        all_points_sum = sum(r["points"] for r in results)

        first_places = sum(1 for r in counting_results if r.get("place") == 1)

        dropped_days = sorted(r["day"] for r in dropped_results)

        output.append({
            "player": player,
            "season_points": season_points,
            "starts": starts,
            "dropped_days": dropped_days,
            "first_places": first_places,
            "all_points_sum": all_points_sum,
        })

    # Ranking
    rankable = [p for p in output if p["starts"] >= min_starts]
    not_rankable = [p for p in output if p["starts"] < min_starts]

    rankable.sort(key=lambda p: (-p["season_points"], -p["first_places"], -p["all_points_sum"], p["player"]))

    # assign ranks, with ties sharing rank
    ranks = {}
    current_rank = 1
    i = 0
    while i < len(rankable):
        j = i
        while j < len(rankable) and \
              rankable[j]["season_points"] == rankable[i]["season_points"] and \
              rankable[j]["first_places"] == rankable[i]["first_places"] and \
              rankable[j]["all_points_sum"] == rankable[i]["all_points_sum"]:
            j += 1
        for k in range(i, j):
            ranks[rankable[k]["player"]] = current_rank
        current_rank += (j - i)
        i = j

    # within same rank, alphabetical order
    # re-sort rankable by (rank, player) for final order
    rankable_final = sorted(rankable, key=lambda p: (ranks[p["player"]], p["player"]))

    not_rankable_final = sorted(not_rankable, key=lambda p: p["player"])

    result = []
    for p in rankable_final:
        result.append({
            "rank": ranks[p["player"]],
            "player": p["player"],
            "points": p["season_points"],
            "starts": p["starts"],
            "dropped": p["dropped_days"]
        })
    for p in not_rankable_final:
        result.append({
            "rank": None,
            "player": p["player"],
            "points": p["season_points"],
            "starts": p["starts"],
            "dropped": p["dropped_days"]
        })

    return result


def solve(data):
    return _solve_with_places(data)

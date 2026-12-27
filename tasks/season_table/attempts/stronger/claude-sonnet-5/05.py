def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of results: dict(day=, points=, is_dq=bool, place=)
    player_results = {}

    for event in events:
        day = event["day"]
        results = event["results"]
        # group by place for tied players (only non-null places)
        place_groups = {}
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                continue
            place_groups.setdefault(place, []).append(player)

        # compute points for each place group
        place_points = {}
        for place, players in place_groups.items():
            n = len(players)
            total = 0
            for i in range(n):
                idx = place - 1 + i
                if idx < len(points_table):
                    total += points_table[idx]
            pts = total // n
            place_points[place] = pts

        is_early = day <= half_until

        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                pts = 0
                is_dq = True
            else:
                pts = place_points[place]
                is_dq = False
            if is_early:
                pts = -(-pts // 2)  # ceil division for half, rounded up

            player_results.setdefault(player, []).append({
                "day": day,
                "points": pts,
                "is_dq": is_dq,
                "place": place
            })

    output_entries = []

    for player, results in player_results.items():
        starts = len(results)
        n_best = best

        # Determine which results count
        # DQs are never dropped, use up one of best each
        dq_results = [r for r in results if r["is_dq"]]
        non_dq_results = [r for r in results if not r["is_dq"]]

        num_dq = len(dq_results)
        remaining_best = n_best - num_dq

        if remaining_best < 0:
            remaining_best = 0

        # sort non_dq_results by points desc, then day desc (later day first)
        sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]), reverse=False)
        # we want highest points first, and among equal points, later day first
        sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]))
        # the above: primary key -points ascending (so highest points first), 
        # secondary key day ascending -> but we want later day first among ties
        # let's redo with explicit tuple using negative-like trick on day won't work for strings
        # Instead sort with custom key

        sorted_non_dq = sorted(non_dq_results, key=lambda r: (-r["points"], r["day"]))
        # this sorts by points descending, then day ascending - wrong, we want day descending for ties
        # fix: use reverse on day by negating via tuple trick won't work with strings, use custom comparator

        import functools
        def cmp(a, b):
            if a["points"] != b["points"]:
                return -1 if a["points"] > b["points"] else 1
            if a["day"] != b["day"]:
                return -1 if a["day"] > b["day"] else 1
            return 0

        sorted_non_dq = sorted(non_dq_results, key=functools.cmp_to_key(cmp))

        counted_non_dq = sorted_non_dq[:remaining_best]
        dropped_non_dq = sorted_non_dq[remaining_best:]

        counted_results = dq_results + counted_non_dq
        dropped_results = dropped_non_dq

        season_points = sum(r["points"] for r in counted_results)

        # number of first places among counted results
        first_places = sum(1 for r in counted_results if r["place"] == 1)

        # total points of all results (dropped included)
        total_points_all = sum(r["points"] for r in results)

        dropped_days = sorted(r["day"] for r in dropped_results)

        output_entries.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_points_all": total_points_all,
        })

    # Determine ranking
    rankable = [e for e in output_entries if e["starts"] >= min_starts]
    not_rankable = [e for e in output_entries if e["starts"] < min_starts]

    # sort rankable by points desc, first_places desc, total_points_all desc
    rankable.sort(key=lambda e: (-e["points"], -e["first_places"], -e["total_points_all"], e["player"]))

    # assign ranks
    rank = 0
    prev_key = None
    count = 0
    final_rankable = []
    for e in rankable:
        count += 1
        key = (e["points"], e["first_places"], e["total_points_all"])
        if key != prev_key:
            rank = count
            prev_key = key
        final_rankable.append({
            "rank": rank,
            "player": e["player"],
            "points": e["points"],
            "starts": e["starts"],
            "dropped": e["dropped"]
        })

    not_rankable.sort(key=lambda e: e["player"])
    final_not_rankable = []
    for e in not_rankable:
        final_not_rankable.append({
            "rank": None,
            "player": e["player"],
            "points": e["points"],
            "starts": e["starts"],
            "dropped": e["dropped"]
        })

    # within same rank, alphabetical order
    # need to re-sort groups with same rank alphabetically
    result_list = []
    i = 0
    while i < len(final_rankable):
        j = i
        while j < len(final_rankable) and final_rankable[j]["rank"] == final_rankable[i]["rank"]:
            j += 1
        group = sorted(final_rankable[i:j], key=lambda e: e["player"])
        result_list.extend(group)
        i = j

    result_list.extend(final_not_rankable)

    return result_list

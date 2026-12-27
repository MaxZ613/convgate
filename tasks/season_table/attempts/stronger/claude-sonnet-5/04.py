def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of results: dict(day, points, place_for_firsts (is first?), is_dq, raw_points_no_drop)
    player_results = {}

    for event in events:
        day = event["day"]
        results = event["results"]
        # group by place for ties, skip null (DQ) players for place grouping
        active = [r for r in results if r["place"] is not None]
        dq = [r for r in results if r["place"] is None]

        # group active by place
        place_groups = {}
        for r in active:
            place_groups.setdefault(r["place"], []).append(r["player"])

        is_early = day <= half_until

        for place, players in place_groups.items():
            n = len(players)
            # sum points for places place, place+1, ..., place+n-1 (1-indexed places)
            total = 0
            for i in range(n):
                p = place + i
                if p - 1 < len(points_table):
                    total += points_table[p - 1]
                else:
                    total += 0
            share = total // n  # rounded down
            for pl in players:
                pts = share
                if is_early:
                    pts = -(-pts // 2)  # ceil division for half, rounded up
                is_first = (place == 1)
                player_results.setdefault(pl, []).append({
                    "day": day,
                    "points": pts,
                    "is_first": is_first,
                    "is_dq": False
                })

        for r in dq:
            pl = r["player"]
            player_results.setdefault(pl, []).append({
                "day": r.get("day", day) if False else day,
                "points": 0,
                "is_first": False,
                "is_dq": True
            })

    output = []

    for player, results in player_results.items():
        starts = len(results)
        dqs = [r for r in results if r["is_dq"]]
        non_dqs = [r for r in results if not r["is_dq"]]

        num_dq = len(dqs)
        remaining_slots = best - num_dq

        if remaining_slots < 0:
            remaining_slots = 0

        # sort non_dqs by points desc, then day desc (later day first)
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
        # we want: points desc primary, day desc (later first) secondary
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
        # wait: -r["points"] ascending gives points desc. For day, we want later day first => descending day.
        # sorted ascending by day gives earlier first; we need descending. Let's redo properly.

        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"],), )
        # now handle day tie-break manually with a stable approach
        # Let's just use a key that sorts correctly: primary -points ascending (points desc), secondary day descending
        def sort_key(r):
            return (-r["points"], r["day"])
        # for day descending, we can negate but day is a string; instead use reverse logic differently
        # We'll sort by day descending first (stable), then by points descending (stable)
        temp = sorted(non_dqs, key=lambda r: r["day"], reverse=True)
        sorted_non_dqs = sorted(temp, key=lambda r: -r["points"])

        counted_non_dqs = sorted_non_dqs[:remaining_slots]
        dropped_non_dqs = sorted_non_dqs[remaining_slots:]

        counted_results = dqs + counted_non_dqs
        dropped_results = dropped_non_dqs

        season_points = sum(r["points"] for r in counted_results)
        num_firsts = sum(1 for r in counted_results if r["is_first"])
        total_points_all = sum(r["points"] for r in results)

        dropped_days = sorted(r["day"] for r in dropped_results)

        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "_num_firsts": num_firsts,
            "_total_points_all": total_points_all
        })

    # Determine ranking
    ranked_candidates = [p for p in output if p["starts"] >= min_starts]
    unranked = [p for p in output if p["starts"] < min_starts]

    # sort ranked_candidates by points desc, firsts desc, total_points_all desc
    ranked_candidates.sort(key=lambda p: (-p["points"], -p["_num_firsts"], -p["_total_points_all"]))

    # assign ranks with ties
    final_output = []
    rank = 0
    i = 0
    n = len(ranked_candidates)
    while i < n:
        j = i
        while j < n and (ranked_candidates[j]["points"] == ranked_candidates[i]["points"] and
                          ranked_candidates[j]["_num_firsts"] == ranked_candidates[i]["_num_firsts"] and
                          ranked_candidates[j]["_total_points_all"] == ranked_candidates[i]["_total_points_all"]):
            j += 1
        current_rank = i + 1
        group = ranked_candidates[i:j]
        group.sort(key=lambda p: p["player"])
        for p in group:
            final_output.append({
                "rank": current_rank,
                "player": p["player"],
                "points": p["points"],
                "starts": p["starts"],
                "dropped": p["dropped"]
            })
        i = j

    unranked.sort(key=lambda p: p["player"])
    for p in unranked:
        final_output.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })

    return final_output

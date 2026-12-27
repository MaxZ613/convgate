from datetime import date

def solve(data):
    events = data.get("events", [])
    points_table = data.get("points", [])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # player -> list of results: dict(day, points, place_is_first(bool), dq(bool))
    player_results = {}

    for ev in events:
        day = ev["day"]
        results = ev.get("results", [])
        # group by place (non-null)
        place_groups = {}
        for r in results:
            name = r["player"]
            place = r.get("place")
            if name not in player_results:
                player_results[name] = []
            if place is None:
                player_results[name].append({"day": day, "pts": 0, "dq": True, "first": False})
            else:
                place_groups.setdefault(place, []).append(name)

        for place, names in place_groups.items():
            n = len(names)
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i  # 0-indexed position among places list
                if idx < len(points_table):
                    total_pts += points_table[idx]
                else:
                    total_pts += 0
            share = total_pts // n  # floor division, non-negative values assumed
            # half season rule
            if day <= half_until:
                share = -(-share // 2)  # ceil division
            is_first = (place == 1)
            for name in names:
                player_results.setdefault(name, []).append({
                    "day": day, "pts": share, "dq": False, "first": is_first
                })

    output = []

    for name, res_list in player_results.items():
        starts = len(res_list)
        dq_list = [r for r in res_list if r["dq"]]
        non_dq = [r for r in res_list if not r["dq"]]

        num_dq = len(dq_list)
        remaining_slots = best - num_dq
        if remaining_slots < 0:
            remaining_slots = 0

        # sort non_dq by points desc, then by day desc (later day first)
        sorted_non_dq = sorted(non_dq, key=lambda r: (-r["pts"], r["day"]), reverse=False)
        # need: higher points first; among equal points, later day first
        sorted_non_dq = sorted(non_dq, key=lambda r: (-r["pts"], [int(x) for x in r["day"].split("-")]), reverse=False)
        # fix: later day first means descending day order within same points
        # let's do custom sort
        def sort_key(r):
            return (-r["pts"], r["day"])
        # we want ascending by (-pts) i.e. descending pts, and for same pts, descending day (later first)
        sorted_non_dq = sorted(non_dq, key=lambda r: (-r["pts"], r["day"]), reverse=False)
        # the above sorts day ascending within same pts group, but we want descending (later first)
        # let's redo properly:
        sorted_non_dq = sorted(non_dq, key=lambda r: r["day"], reverse=True)  # later day first
        sorted_non_dq = sorted(sorted_non_dq, key=lambda r: -r["pts"])  # stable sort, higher pts first

        counted_non_dq = sorted_non_dq[:remaining_slots]
        dropped_non_dq = sorted_non_dq[remaining_slots:]

        counted_results = dq_list + counted_non_dq
        season_points = sum(r["pts"] for r in counted_results)

        # first places among counted results
        num_first = sum(1 for r in counted_results if r["first"])

        # total points all results (dropped included)
        total_all_points = sum(r["pts"] for r in res_list)

        dropped_days = sorted([r["day"] for r in dropped_non_dq])

        output.append({
            "player": name,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "_num_first": num_first,
            "_total_all": total_all_points,
            "_ranked": starts >= min_starts,
        })

    # Sort for ranking
    ranked_players = [p for p in output if p["_ranked"]]
    unranked_players = [p for p in output if not p["_ranked"]]

    ranked_players.sort(key=lambda p: (-p["points"], -p["_num_first"], -p["_total_all"], p["player"]))

    # assign ranks, handling ties
    final_ranked = []
    rank = 0
    i = 0
    n = len(ranked_players)
    while i < n:
        j = i
        # find all players tied with i
        while j < n and (
            ranked_players[j]["points"] == ranked_players[i]["points"] and
            ranked_players[j]["_num_first"] == ranked_players[i]["_num_first"] and
            ranked_players[j]["_total_all"] == ranked_players[i]["_total_all"]
        ):
            j += 1
        current_rank = i + 1
        group = ranked_players[i:j]
        group.sort(key=lambda p: p["player"])
        for p in group:
            final_ranked.append({
                "rank": current_rank,
                "player": p["player"],
                "points": p["points"],
                "starts": p["starts"],
                "dropped": p["dropped"],
            })
        i = j

    unranked_players.sort(key=lambda p: p["player"])
    final_unranked = []
    for p in unranked_players:
        final_unranked.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"],
        })

    return final_ranked + final_unranked

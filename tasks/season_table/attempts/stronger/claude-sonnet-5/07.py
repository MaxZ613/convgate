def solve(data):
    events = data.get("events", [])
    points_table = data.get("points", [])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    # sort events by day
    events = sorted(events, key=lambda e: e["day"])

    # player -> list of (day, points, is_dq, place_for_firstplace_check)
    player_results = {}

    for ev in events:
        day = ev["day"]
        results = ev.get("results", [])
        # group by place for ties
        place_groups = {}
        for r in results:
            place = r["place"]
            if place is None:
                continue
            place_groups.setdefault(place, []).append(r["player"])

        for r in results:
            name = r["player"]
            place = r["place"]
            player_results.setdefault(name, [])
            if place is None:
                # DQ
                player_results[name].append({"day": day, "points": 0, "is_dq": True, "is_first": False})
            else:
                tied = place_groups[place]
                n = len(tied)
                # sum points for places place, place+1, ..., place+n-1
                total = 0
                for i in range(n):
                    idx = place - 1 + i
                    if 0 <= idx < len(points_table):
                        total += points_table[idx]
                pts = total // n
                if day <= half_until:
                    pts = -(-pts // 2)  # ceil division
                is_first = (place == 1)
                player_results[name].append({"day": day, "points": pts, "is_dq": is_first and False or is_first, "is_dq2": True})
                player_results[name][-1] = {"day": day, "points": pts, "is_dq": False, "is_first": is_first}

    output_list = []

    for name, res_list in player_results.items():
        starts = len(res_list)

        # separate DQs and non-DQs
        dqs = [r for r in res_list if r["is_dq"]]
        non_dqs = [r for r in res_list if not r["is_dq"]]

        # DQs always count, up to... well "never dropped even if more than best"
        # remaining slots for best go to non-dqs with most points, tie-break later day first
        remaining = best - len(dqs)

        if remaining < 0:
            remaining = 0

        # sort non_dqs by points desc, then day desc (later day first)
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]), reverse=False)
        # we want points desc, then day desc (later first)
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
        # the above sorts by points asc due to double negative... let's redo carefully
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], 
                                                          r["day"]), )
        # Actually let's do it properly: primary key points descending, secondary key day descending
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], r["day"]))
        # This sorts points ascending by negative = descending correctly,
        # but day ascending - we want day descending (later first) as tiebreak
        # Fix: use negative points, and for day use reverse logic with a key trick
        def day_to_num(d):
            return int(d.replace("-", ""))
        sorted_non_dqs = sorted(non_dqs, key=lambda r: (-r["points"], -day_to_num(r["day"])))

        counted_non_dqs = sorted_non_dqs[:remaining]
        dropped_non_dqs = sorted_non_dqs[remaining:]

        counted_results = dqs + counted_non_dqs
        dropped_results = dropped_non_dqs

        season_points = sum(r["points"] for r in counted_results)
        first_places = sum(1 for r in counted_results if r.get("is_first", False))
        total_points_all = sum(r["points"] for r in res_list)

        dropped_days = sorted(r["day"] for r in dropped_results)

        output_list.append({
            "player": name,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_points_all": total_points_all,
        })

    # Ranking
    ranked_candidates = [p for p in output_list if p["starts"] >= min_starts]
    unranked_candidates = [p for p in output_list if p["starts"] < min_starts]

    # sort ranked candidates
    ranked_candidates.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_points_all"], p["player"]))

    # assign ranks
    result_output = []
    rank = 0
    prev_key = None
    count = 0
    for p in ranked_candidates:
        count += 1
        key = (p["points"], p["first_places"], p["total_points_all"])
        if key != prev_key:
            rank = count
            prev_key = key
        result_output.append({
            "rank": rank,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"],
        })

    # unranked, alphabetical
    unranked_candidates.sort(key=lambda p: p["player"])
    for p in unranked_candidates:
        result_output.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"],
        })

    return result_output

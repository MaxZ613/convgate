def solve(data):
    from collections import defaultdict
    
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    events_sorted = sorted(events, key=lambda e: e["day"])
    
    player_results = defaultdict(list)
    
    for ev in events_sorted:
        day = ev["day"]
        results = ev["results"]
        place_groups = defaultdict(list)
        dq_players = []
        for r in results:
            name = r["player"]
            place = r["place"]
            if place is None:
                dq_players.append(name)
            else:
                place_groups[place].append(name)
        
        is_half = day <= half_until
        
        for place, names in place_groups.items():
            n = len(names)
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i
                if idx < len(points_table):
                    total_pts += points_table[idx]
            shared = total_pts // n
            if is_half:
                shared = -(-shared // 2)
            for name in names:
                player_results[name].append({
                    "day": day,
                    "points": shared,
                    "is_dq": False,
                    "place": place
                })
        
        for name in dq_players:
            player_results[name].append({
                "day": day,
                "points": 0,
                "is_dq": True,
                "place": None
            })
    
    player_data = {}
    
    for name, results in player_results.items():
        starts = len(results)
        
        dq_results = [r for r in results if r["is_dq"]]
        non_dq_results = [r for r in results if not r["is_dq"]]
        
        num_dq = len(dq_results)
        
        if num_dq >= best:
            counted = dq_results[:]
            dropped = non_dq_results[:]
        else:
            remaining_slots = best - num_dq
            temp = sorted(non_dq_results, key=lambda r: r["day"], reverse=True)
            sorted_non_dq = sorted(temp, key=lambda r: r["points"], reverse=True)
            
            counted_non_dq = sorted_non_dq[:remaining_slots]
            dropped_non_dq = sorted_non_dq[remaining_slots:]
            
            counted = dq_results + counted_non_dq
            dropped = dropped_non_dq
        
        season_points = sum(r["points"] for r in counted)
        total_points_all = sum(r["points"] for r in results)
        
        first_places = sum(1 for r in counted if (not r["is_dq"]) and r["place"] == 1)
        
        dropped_days = sorted(r["day"] for r in dropped)
        
        player_data[name] = {
            "player": name,
            "season_points": season_points,
            "total_points_all": total_points_all,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
        }
    
    all_names = sorted(player_data.keys())
    
    rankable = [player_data[n] for n in all_names if player_data[n]["starts"] >= min_starts]
    not_rankable_names = [n for n in all_names if player_data[n]["starts"] < min_starts]
    
    rankable_sorted = sorted(
        rankable,
        key=lambda p: (-p["season_points"], -p["first_places"], -p["total_points_all"], p["player"])
    )
    
    ranks = {}
    current_rank = 0
    prev_key = None
    count_seen = 0
    for p in rankable_sorted:
        count_seen += 1
        key = (p["season_points"], p["first_places"], p["total_points_all"])
        if key != prev_key:
            current_rank = count_seen
            prev_key = key
        ranks[p["player"]] = current_rank
    
    ranked_output = []
    for p in rankable_sorted:
        ranked_output.append({
            "rank": ranks[p["player"]],
            "player": p["player"],
            "points": p["season_points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })
    
    ranked_output.sort(key=lambda x: (x["rank"], x["player"]))
    
    for n in sorted(not_rankable_names):
        p = player_data[n]
        ranked_output.append({
            "rank": None,
            "player": p["player"],
            "points": p["season_points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })
    
    return ranked_output

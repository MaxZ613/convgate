def solve(data):
    import math
    from collections import defaultdict
    
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    events_sorted = sorted(events, key=lambda e: e["day"])
    
    # player -> list of (day, points, is_disq, is_first)
    player_results = defaultdict(list)
    
    for event in events_sorted:
        day = event["day"]
        results = event["results"]
        is_early = day <= half_until
        
        place_groups = defaultdict(list)
        disq_players = []
        
        for r in results:
            if r["place"] is None:
                disq_players.append(r["player"])
            else:
                place_groups[r["place"]].append(r["player"])
        
        for place, players in place_groups.items():
            n = len(players)
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i
                if idx < len(points_table):
                    total_pts += points_table[idx]
            shared_pts = total_pts // n
            if is_early:
                shared_pts = math.ceil(shared_pts / 2)
            
            is_first = (place == 1)
            for player in players:
                player_results[player].append((day, shared_pts, False, is_first))
        
        for player in disq_players:
            player_results[player].append((day, 0, True, False))
    
    final_output = []
    
    for player, results in player_results.items():
        starts = len(results)
        
        disq_results = [r for r in results if r[2]]
        normal_results = [r for r in results if not r[2]]
        
        num_disq = len(disq_results)
        remaining_best = max(0, best - num_disq)
        
        # Sort normal: highest points first, then latest day first
        normal_sorted = sorted(normal_results, key=lambda x: (x[1], x[0]), reverse=True)
        
        counting_normal = normal_sorted[:remaining_best]
        dropped_normal = normal_sorted[remaining_best:]
        
        counting_results = disq_results + counting_normal
        dropped_results = dropped_normal
        
        season_points = sum(r[1] for r in counting_results)
        all_points_sum = sum(r[1] for r in results)
        first_places = sum(1 for r in counting_results if r[3])
        
        dropped_days = sorted(r[0] for r in dropped_results)
        ranked = starts >= min_starts
        
        final_output.append({
            "player": player,
            "season_points": season_points,
            "starts": starts,
            "dropped_days": dropped_days,
            "first_places": first_places,
            "all_points_sum": all_points_sum,
            "ranked": ranked,
        })
    
    ranked_players = sorted(
        [p for p in final_output if p["ranked"]],
        key=lambda p: (-p["season_points"], -p["first_places"], -p["all_points_sum"], p["player"])
    )
    unranked_players = sorted(
        [p for p in final_output if not p["ranked"]],
        key=lambda p: p["player"]
    )
    
    result = []
    rank = 1
    i = 0
    while i < len(ranked_players):
        p = ranked_players[i]
        j = i
        while j < len(ranked_players) and (
            ranked_players[j]["season_points"] == p["season_points"] and
            ranked_players[j]["first_places"] == p["first_places"] and
            ranked_players[j]["all_points_sum"] == p["all_points_sum"]
        ):
            j += 1
        for k in range(i, j):
            result.append({
                "rank": rank,
                "player": ranked_players[k]["player"],
                "points": ranked_players[k]["season_points"],
                "starts": ranked_players[k]["starts"],
                "dropped": ranked_players[k]["dropped_days"],
            })
        rank += (j - i)
        i = j
    
    for p in unranked_players:
        result.append({
            "rank": None,
            "player": p["player"],
            "points": p["season_points"],
            "starts": p["starts"],
            "dropped": p["dropped_days"],
        })
    
    return result

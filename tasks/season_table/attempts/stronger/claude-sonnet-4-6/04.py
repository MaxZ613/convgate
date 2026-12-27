def solve(data):
    import math
    from datetime import date
    
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    # Collect all results per player
    # For each result: {player, day, place, points, is_disq}
    player_results = {}  # player -> list of result dicts
    
    for event in events:
        day = event["day"]
        results = event["results"]
        is_early = day <= half_until
        
        # Group by place to handle ties
        place_groups = {}  # place -> list of players
        disq_players = []
        
        for r in results:
            if r["place"] is None:
                disq_players.append(r["player"])
            else:
                place = r["place"]
                if place not in place_groups:
                    place_groups[place] = []
                place_groups[place].append(r["player"])
        
        # Calculate points for each place group
        for place, players in place_groups.items():
            n = len(players)
            # They occupy places: place, place+1, ..., place+n-1
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i  # 0-based index
                if idx < len(points_table):
                    total_pts += points_table[idx]
            shared_pts = total_pts // n  # floor division
            
            if is_early:
                # half, rounded up
                shared_pts = math.ceil(shared_pts / 2)
            
            for player in players:
                if player not in player_results:
                    player_results[player] = []
                player_results[player].append({
                    "day": day,
                    "place": place,
                    "points": shared_pts,
                    "is_disq": False,
                    "is_early": is_early
                })
        
        # Disqualified players get 0 points
        for player in disq_players:
            if player not in player_results:
                player_results[player] = []
            player_results[player].append({
                "day": day,
                "place": None,
                "points": 0,
                "is_disq": True,
                "is_early": is_early
            })
    
    output = []
    
    for player, results in player_results.items():
        starts = len(results)
        
        disq_results = [r for r in results if r["is_disq"]]
        non_disq_results = [r for r in results if not r["is_disq"]]
        
        num_disq = len(disq_results)
        remaining_best = best - num_disq
        
        # Sort non_disq by points desc, then day desc (later day first for equal points)
        non_disq_sorted = sorted(non_disq_results, key=lambda r: (r["points"], r["day"]), reverse=True)
        
        if remaining_best <= 0:
            # All non-disq results are dropped
            counting = disq_results[:]
            dropped = non_disq_results[:]
        else:
            counting_non_disq = non_disq_sorted[:remaining_best]
            dropped_non_disq = non_disq_sorted[remaining_best:]
            counting = disq_results + counting_non_disq
            dropped = dropped_non_disq
        
        season_points = sum(r["points"] for r in counting)
        
        # For ranking tiebreakers:
        # 1. Number of first places among counting results
        first_places = sum(1 for r in counting if r["place"] == 1)
        
        # 2. Total points of all results (including dropped)
        total_all_points = sum(r["points"] for r in results)
        
        # Dropped days, earliest first
        dropped_days = sorted(r["day"] for r in dropped)
        
        ranked = starts >= min_starts
        
        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "ranked": ranked,
            "first_places": first_places,
            "total_all_points": total_all_points
        })
    
    # Sort ranked players
    ranked_players = [p for p in output if p["ranked"]]
    unranked_players = [p for p in output if not p["ranked"]]
    
    ranked_players.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_all_points"], p["player"]))
    unranked_players.sort(key=lambda p: p["player"])
    
    # Assign ranks
    result = []
    rank = 1
    i = 0
    while i < len(ranked_players):
        p = ranked_players[i]
        # Find all with same rank criteria
        j = i
        while j < len(ranked_players) and (
            ranked_players[j]["points"] == p["points"] and
            ranked_players[j]["first_places"] == p["first_places"] and
            ranked_players[j]["total_all_points"] == p["total_all_points"]
        ):
            j += 1
        for k in range(i, j):
            result.append({
                "rank": rank,
                "player": ranked_players[k]["player"],
                "points": ranked_players[k]["points"],
                "starts": ranked_players[k]["starts"],
                "dropped": ranked_players[k]["dropped"]
            })
        rank += (j - i)
        i = j
    
    for p in unranked_players:
        result.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })
    
    return result

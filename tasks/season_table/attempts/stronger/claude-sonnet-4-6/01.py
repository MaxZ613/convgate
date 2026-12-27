import math
from datetime import date

def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    # Sort events by day
    events_sorted = sorted(events, key=lambda e: e["day"])
    
    # For each player, collect their results
    # result: {"day": str, "points": int, "place": int or null, "is_early": bool}
    player_results = {}  # player -> list of result dicts
    
    for event in events_sorted:
        day = event["day"]
        is_early = day <= half_until
        results = event["results"]
        
        # Group by place to handle ties
        # First, compute points for each result
        place_groups = {}  # place -> list of players (null place = disqualified)
        for r in results:
            place = r["place"]
            if place not in place_groups:
                place_groups[place] = []
            place_groups[place].append(r["player"])
        
        for r in results:
            player = r["player"]
            place = r["place"]
            
            if place is None:
                # Disqualified
                pts = 0
            else:
                # Find all tied players at this place
                tied_players = place_groups[place]
                n_tied = len(tied_players)
                # Places they occupy: place, place+1, ..., place+n_tied-1
                total_pts = 0
                for i in range(n_tied):
                    p_idx = place - 1 + i  # 0-indexed
                    if p_idx < len(points_table):
                        total_pts += points_table[p_idx]
                pts = total_pts // n_tied
            
            # Apply early season halving (round up)
            if is_early:
                pts = math.ceil(pts / 2)
            
            if player not in player_results:
                player_results[player] = []
            
            player_results[player].append({
                "day": day,
                "points": pts,
                "place": place,  # None if disqualified
                "is_disq": place is None
            })
    
    output = []
    
    for player, results in player_results.items():
        starts = len(results)
        
        # Separate disqualifications from valid results
        disq_results = [r for r in results if r["is_disq"]]
        valid_results = [r for r in results if not r["is_disq"]]
        
        # Disqualifications always count, use up slots in best
        n_disq = len(disq_results)
        remaining_best = max(0, best - n_disq)
        
        # From valid results, pick top `remaining_best` by points, ties broken by later day first
        # Sort valid results: by points desc, then by day desc (later day first)
        valid_sorted = sorted(valid_results, key=lambda r: (r["points"], r["day"]), reverse=True)
        
        counting_valid = valid_sorted[:remaining_best]
        dropped_valid = valid_sorted[remaining_best:]
        
        # All disq results count
        counting = disq_results + counting_valid
        dropped = dropped_valid
        
        # Season points
        season_points = sum(r["points"] for r in counting)
        
        # Number of first places among counting results
        first_places = sum(1 for r in counting if r["place"] == 1)
        
        # Total points of all results (for tiebreaker)
        total_all_points = sum(r["points"] for r in results)
        
        # Dropped days, earliest first
        dropped_days = sorted(r["day"] for r in dropped)
        
        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped_days": dropped_days,
            "first_places": first_places,
            "total_all_points": total_all_points,
            "ranked": starts >= min_starts
        })
    
    # Ranking
    ranked = [p for p in output if p["ranked"]]
    unranked = [p for p in output if not p["ranked"]]
    
    # Sort ranked players
    ranked.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_all_points"], p["player"]))
    
    # Assign ranks (with ties)
    result_list = []
    rank = 1
    i = 0
    while i < len(ranked):
        p = ranked[i]
        # Find all with same rank criteria
        j = i
        while j < len(ranked) and (ranked[j]["points"] == p["points"] and 
                                     ranked[j]["first_places"] == p["first_places"] and
                                     ranked[j]["total_all_points"] == p["total_all_points"]):
            j += 1
        # i..j-1 share rank `rank`
        group = ranked[i:j]
        group.sort(key=lambda x: x["player"])
        for pl in group:
            result_list.append({"rank": rank, "player": pl["player"], "points": pl["points"],
                                 "starts": pl["starts"], "dropped": pl["dropped_days"]})
        rank += (j - i)
        i = j
    
    unranked.sort(key=lambda p: p["player"])
    for pl in unranked:
        result_list.append({"rank": None, "player": pl["player"], "points": pl["points"],
                             "starts": pl["starts"], "dropped": pl["dropped_days"]})
    
    return result_list

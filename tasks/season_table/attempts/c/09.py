import json
from datetime import datetime
from math import ceil
from collections import defaultdict

def solve(data):
    events = data["events"]
    points_list = data["points"]
    best = data["best"]
    half_until = datetime.strptime(data["half_until"], "%Y-%m-%d").date()
    min_starts = data["min_starts"]
    
    # Collect all results for each player
    player_results = defaultdict(list)
    
    for event in events:
        event_day = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early = event_day <= half_until
        
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            
            if place is None:
                # Disqualification
                points = 0
            else:
                # Count tied players at this place
                tied_count = sum(1 for r in event["results"] if r["place"] == place)
                
                # Sum points for all tied places
                total_points = 0
                for i in range(place - 1, place - 1 + tied_count):
                    if i < len(points_list):
                        total_points += points_list[i]
                
                # Divide by number of tied players
                points = total_points // tied_count
            
            # Apply early season half
            if is_early and place is not None:
                points = ceil(points / 2)
            
            player_results[player].append({
                "day": event_day,
                "day_str": event["day"],
                "place": place,
                "points": points
            })
    
    # Process each player's results
    ranking_data = []
    
    for player in sorted(player_results.keys()):
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from regular results
        disqs = [r for r in results if r["place"] is None]
        regular = [r for r in results if r["place"] is not None]
        
        # Sort regular results by points (desc) then by day (desc)
        regular.sort(key=lambda r: (-r["points"], -r["day"].toordinal()))
        
        # Select which results count
        num_disqs = len(disqs)
        num_regular_to_keep = max(0, best - num_disqs)
        counting_regular = regular[:num_regular_to_keep]
        dropped_regular = regular[num_regular_to_keep:]
        
        counting_results = disqs + counting_regular
        
        # Calculate season points
        season_points = sum(r["points"] for r in counting_results)
        
        # Count first places (place == 1) in counting results
        first_places = sum(1 for r in counting_results if r["place"] == 1)
        
        # Sum all points (for tiebreaker)
        all_points_sum = sum(r["points"] for r in results)
        
        # Get dropped days
        dropped_days = sorted([r["day_str"] for r in dropped_regular])
        
        ranking_data.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "all_points_sum": all_points_sum,
            "is_ranked": starts >= min_starts
        })
    
    # Separate ranked and unranked
    ranked = [r for r in ranking_data if r["is_ranked"]]
    unranked = [r for r in ranking_data if not r["is_ranked"]]
    
    # Sort ranked by points (desc), first_places (desc), all_points_sum (desc)
    ranked.sort(key=lambda r: (-r["points"], -r["first_places"], -r["all_points_sum"], r["player"]))
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for i, r in enumerate(ranked):
        key = (r["points"], r["first_places"], r["all_points_sum"])
        if key != prev_key:
            current_rank = i + 1
            prev_key = key
        
        result.append({
            "rank": current_rank,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"]
        })
    
    # Add unranked players (sorted alphabetically)
    unranked.sort(key=lambda r: r["player"])
    
    for r in unranked:
        result.append({
            "rank": None,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"]
        })
    
    return result

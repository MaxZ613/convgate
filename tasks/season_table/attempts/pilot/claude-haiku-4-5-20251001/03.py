import json
from datetime import datetime
from math import ceil
from collections import defaultdict

def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    half_until_date = datetime.strptime(half_until, "%Y-%m-%d").date()
    
    # Parse all results for each player
    player_results = defaultdict(list)
    
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early = event_date <= half_until_date
        
        # Group results by place to handle ties
        place_groups = defaultdict(list)
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            place_groups[place].append(player)
        
        # Calculate points for each place
        place_points = {}
        for place in sorted(place_groups.keys()):
            if place is None:
                place_points[None] = 0
            else:
                # Get points for this place (0-indexed, but places are 1-indexed)
                if place - 1 < len(points_table):
                    base_points = points_table[place - 1]
                else:
                    base_points = 0
                
                # Tied players share points
                num_tied = len(place_groups[place])
                shared_points = base_points // num_tied
                place_points[place] = shared_points
        
        # Apply early season halving and add to player records
        for event_result in event["results"]:
            player = event_result["player"]
            place = event_result["place"]
            
            if place is None:
                pts = 0
            else:
                pts = place_points[place]
            
            if is_early and pts > 0:
                pts = ceil(pts / 2)
            
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "points": pts,
                "place": place,
                "is_disqualified": place is None
            })
    
    # Process each player's results
    final_results = []
    
    for player in sorted(player_results.keys()):
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        disqualifications = [r for r in results if r["is_disqualified"]]
        other_results = [r for r in results if not r["is_disqualified"]]
        
        # Sort other results by points (descending), then by date (descending)
        other_results.sort(key=lambda r: (-r["points"], -r["date"].toordinal()))
        
        # Determine which results count
        num_disqs = len(disqualifications)
        num_other_to_count = min(len(other_results), best - num_disqs)
        
        counted_results = disqualifications + other_results[:num_other_to_count]
        dropped_results = other_results[num_other_to_count:]
        
        # Calculate season points
        season_points = sum(r["points"] for r in counted_results)
        
        # Count first places in counted results
        first_places = sum(1 for r in counted_results if r["place"] == 1)
        
        # Sum all points for tiebreaker
        all_points_sum = sum(r["points"] for r in results)
        
        # Get dropped days, sorted by date
        dropped_days = sorted([r["day"] for r in dropped_results], key=lambda d: datetime.strptime(d, "%Y-%m-%d").date())
        
        final_results.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "all_points_sum": all_points_sum,
            "is_ranked": starts >= min_starts
        })
    
    # Separate ranked and unranked
    ranked = [r for r in final_results if r["is_ranked"]]
    unranked = [r for r in final_results if not r["is_ranked"]]
    
    # Sort ranked players
    ranked.sort(key=lambda r: (-r["points"], -r["first_places"], -r["all_points_sum"], r["player"]))
    
    # Assign ranks
    output = []
    current_rank = 1
    for i, player_info in enumerate(ranked):
        if i > 0:
            prev = ranked[i - 1]
            if (prev["points"] != player_info["points"] or 
                prev["first_places"] != player_info["first_places"] or
                prev["all_points_sum"] != player_info["all_points_sum"]):
                current_rank = i + 1
        
        output.append({
            "rank": current_rank,
            "player": player_info["player"],
            "points": player_info["points"],
            "starts": player_info["starts"],
            "dropped": player_info["dropped"]
        })
    
    # Add unranked players in alphabetical order
    unranked.sort(key=lambda r: r["player"])
    for player_info in unranked:
        output.append({
            "rank": None,
            "player": player_info["player"],
            "points": player_info["points"],
            "starts": player_info["starts"],
            "dropped": player_info["dropped"]
        })
    
    return output

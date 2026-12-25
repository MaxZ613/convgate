import json
from datetime import datetime
from collections import defaultdict
import math

def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    half_until_date = datetime.strptime(half_until, "%Y-%m-%d").date()
    
    # Collect all results for each player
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
        for place in sorted([p for p in place_groups.keys() if p is not None]):
            if place <= len(points_table):
                # This place and potentially more places tied together
                tied_players = place_groups[place]
                num_tied = len(tied_players)
                # Points for places from place to place+num_tied-1
                point_sum = sum(points_table[p-1] if p <= len(points_table) else 0 
                               for p in range(place, place + num_tied))
                shared_points = point_sum // num_tied
            else:
                shared_points = 0
            place_points[place] = shared_points
        
        # Record results for each player
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            
            if place is None:
                # Disqualification
                point_value = 0
            else:
                point_value = place_points[place]
            
            # Apply early season half points
            if is_early:
                point_value = math.ceil(point_value / 2)
            
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "place": place,
                "points": point_value,
                "is_disq": place is None
            })
    
    # Determine which results count for each player
    ranking_data = []
    
    for player, results in player_results.items():
        starts = len(results)
        
        # Separate disqualifications and other results
        disqs = [r for r in results if r["is_disq"]]
        others = [r for r in results if not r["is_disq"]]
        
        # Sort others by points (desc) then by date (desc)
        others.sort(key=lambda x: (-x["points"], -x["date"].timestamp()))
        
        # Select which results count
        results_to_count = disqs.copy()
        remaining_slots = best - len(disqs)
        results_to_count.extend(others[:remaining_slots])
        
        dropped = others[remaining_slots:]
        
        season_points = sum(r["points"] for r in results_to_count)
        
        # Count first places (place == 1) among results that count
        first_places = sum(1 for r in results_to_count if r["place"] == 1)
        
        # Total points from all results (for tiebreaker)
        total_points = sum(r["points"] for r in results)
        
        dropped_days = sorted([r["day"] for r in dropped])
        
        ranking_data.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_points": total_points,
            "is_ranked": starts >= min_starts
        })
    
    # Separate ranked and unranked
    ranked = [r for r in ranking_data if r["is_ranked"]]
    unranked = [r for r in ranking_data if not r["is_ranked"]]
    
    # Sort ranked players
    ranked.sort(key=lambda x: (-x["points"], -x["first_places"], -x["total_points"], x["player"]))
    
    # Assign ranks
    output = []
    current_rank = 1
    for i, player_data in enumerate(ranked):
        if i > 0:
            prev = ranked[i-1]
            if (player_data["points"] == prev["points"] and 
                player_data["first_places"] == prev["first_places"] and
                player_data["total_points"] == prev["total_points"]):
                player_data["rank"] = output[-1]["rank"]
            else:
                player_data["rank"] = i + 1
        else:
            player_data["rank"] = 1
        
        output.append({
            "rank": player_data["rank"],
            "player": player_data["player"],
            "points": player_data["points"],
            "starts": player_data["starts"],
            "dropped": player_data["dropped"]
        })
    
    # Sort unranked alphabetically and add to output
    unranked.sort(key=lambda x: x["player"])
    for player_data in unranked:
        output.append({
            "rank": None,
            "player": player_data["player"],
            "points": player_data["points"],
            "starts": player_data["starts"],
            "dropped": player_data["dropped"]
        })
    
    return output

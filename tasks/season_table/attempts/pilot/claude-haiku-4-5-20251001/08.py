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
    
    # Collect all results for each player
    player_results = defaultdict(list)
    
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "place": place,
                "is_early": event_date <= half_until_date
            })
    
    # Calculate points for each result
    for player in player_results:
        for result in player_results[player]:
            if result["place"] is None:
                # Disqualified
                result["points"] = 0
            else:
                place = result["place"]
                # Find points for this place
                if place <= len(points_table):
                    base_points = points_table[place - 1]
                else:
                    base_points = 0
                
                # Handle ties: need to find all players with same place in same event
                result["points"] = base_points
                
                # Apply half-season modifier
                if result["is_early"]:
                    result["points"] = ceil(result["points"] / 2)
    
    # Now handle ties properly by looking at events
    event_map = defaultdict(list)
    for event in events:
        event_date = event["day"]
        for result in event["results"]:
            event_map[event_date].append(result)
    
    # Recalculate with tie handling
    player_results = defaultdict(list)
    
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early = event_date <= half_until_date
        
        # Group by place
        place_groups = defaultdict(list)
        for result in event["results"]:
            place_groups[result["place"]].append(result)
        
        for place, group in place_groups.items():
            if place is None:
                # Disqualified
                for result in group:
                    player = result["player"]
                    player_results[player].append({
                        "day": event["day"],
                        "date": event_date,
                        "place": place,
                        "points": 0,
                        "is_early": is_early
                    })
            else:
                # Non-disqualified
                num_tied = len(group)
                if place <= len(points_table):
                    # Points for places place, place+1, ..., place+num_tied-1
                    total_points = sum(points_table[place + i - 1] if place + i - 1 < len(points_table) else 0 
                                      for i in range(num_tied))
                else:
                    total_points = 0
                
                shared_points = total_points // num_tied
                if is_early:
                    shared_points = ceil(shared_points / 2)
                
                for result in group:
                    player = result["player"]
                    player_results[player].append({
                        "day": event["day"],
                        "date": event_date,
                        "place": place,
                        "points": shared_points,
                        "is_early": is_early
                    })
    
    # Determine which results count
    player_season_data = {}
    
    for player in player_results:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and others
        disqs = [r for r in results if r["place"] is None]
        non_disqs = [r for r in results if r["place"] is not None]
        
        # Sort non-disqs by points (descending), then by date (descending)
        non_disqs.sort(key=lambda x: (-x["points"], -x["date"].timestamp()))
        
        # Keep all disqs + top (best - len(disqs)) non-disqs
        to_keep = len(disqs) + max(0, best - len(disqs))
        kept = disqs + non_disqs[:max(0, to_keep - len(disqs))]
        dropped = non_disqs[max(0, to_keep - len(disqs)):]
        
        season_points = sum(r["points"] for r in kept)
        all_points = sum(r["points"] for r in results)
        
        # Count first places in kept results
        first_places = sum(1 for r in kept if r["place"] == 1)
        
        dropped_days = sorted([r["day"] for r in dropped])
        
        player_season_data[player] = {
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "all_points": all_points
        }
    
    # Rank players
    ranked = []
    unranked = []
    
    for player in sorted(player_season_data.keys()):
        data_entry = player_season_data[player]
        if data_entry["starts"] >= min_starts:
            ranked.append((player, data_entry))
        else:
            unranked.append((player, data_entry))
    
    # Sort ranked by: points desc, first_places desc, all_points desc
    ranked.sort(key=lambda x: (-x[1]["points"], -x[1]["first_places"], -x[1]["all_points"], x[0]))
    
    # Assign ranks
    result = []
    current_rank = 1
    for i, (player, data_entry) in enumerate(ranked):
        if i > 0:
            prev = ranked[i-1][1]
            if (prev["points"], prev["first_places"], prev["all_points"]) != (data_entry["points"], data_entry["first_places"], data_entry["all_points"]):
                current_rank = i + 1
        
        result.append({
            "rank": current_rank,
            "player": player,
            "points": data_entry["points"],
            "starts": data_entry["starts"],
            "dropped": data_entry["dropped"]
        })
    
    for player, data_entry in unranked:
        result.append({
            "rank": None,
            "player": player,
            "points": data_entry["points"],
            "starts": data_entry["starts"],
            "dropped": data_entry["dropped"]
        })
    
    return result

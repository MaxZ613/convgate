import json
from datetime import datetime
from math import ceil
from collections import defaultdict

def solve(data):
    events = data["events"]
    points_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    half_until_date = datetime.strptime(half_until, "%Y-%m-%d").date()
    
    # Collect all results for each player
    player_results = defaultdict(list)
    all_players = set()
    
    for event in events:
        event_day = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early_season = event_day <= half_until_date
        
        # Group results by place to handle ties
        place_groups = defaultdict(list)
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            place_groups[place].append((player, place))
        
        # Calculate points for each result
        for place, group in place_groups.items():
            if place is None:  # Disqualified
                for player, _ in group:
                    player_results[player].append({
                        "day": event["day"],
                        "points": 0,
                        "is_disqualification": True,
                        "place": None
                    })
            else:
                # Get points for this place (0-indexed)
                if place - 1 < len(points_list):
                    base_points = points_list[place - 1]
                else:
                    base_points = 0
                
                # Share points among tied players
                num_tied = len(group)
                shared_points = base_points // num_tied
                
                # Apply early season half
                if is_early_season:
                    shared_points = ceil(shared_points / 2)
                
                for player, _ in group:
                    player_results[player].append({
                        "day": event["day"],
                        "points": shared_points,
                        "is_disqualification": False,
                        "place": place
                    })
    
    # Process results for each player
    final_results = []
    
    for player in sorted(all_players):
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and other results
        disqualifications = [r for r in results if r["is_disqualification"]]
        other_results = [r for r in results if not r["is_disqualification"]]
        
        # Sort other results by points (descending), then by day (descending)
        other_results.sort(key=lambda r: (-r["points"], -datetime.strptime(r["day"], "%Y-%m-%d").timestamp()))
        
        # Select which results count
        num_to_keep = best - len(disqualifications)
        counting_results = disqualifications + other_results[:max(0, num_to_keep)]
        dropped_results = other_results[max(0, num_to_keep):]
        
        # Calculate season points
        season_points = sum(r["points"] for r in counting_results)
        
        # Count first places in counting results
        first_places = sum(1 for r in counting_results if r["place"] == 1)
        
        # Calculate total points (all results)
        total_points = sum(r["points"] for r in results)
        
        # Get dropped days
        dropped_days = sorted([r["day"] for r in dropped_results])
        
        # Determine if ranked
        is_ranked = starts >= min_starts
        
        final_results.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "is_ranked": is_ranked,
            "first_places": first_places,
            "total_points": total_points
        })
    
    # Separate ranked and unranked
    ranked = [r for r in final_results if r["is_ranked"]]
    unranked = [r for r in final_results if not r["is_ranked"]]
    
    # Sort ranked by season points (desc), first places (desc), total points (desc)
    ranked.sort(key=lambda r: (-r["points"], -r["first_places"], -r["total_points"], r["player"]))
    
    # Assign ranks
    output = []
    current_rank = 1
    for i, result in enumerate(ranked):
        if i > 0:
            prev = ranked[i-1]
            if (prev["points"] != result["points"] or 
                prev["first_places"] != result["first_places"] or 
                prev["total_points"] != result["total_points"]):
                current_rank = i + 1
        
        output.append({
            "rank": current_rank,
            "player": result["player"],
            "points": result["points"],
            "starts": result["starts"],
            "dropped": result["dropped"]
        })
    
    # Add unranked players sorted alphabetically
    unranked.sort(key=lambda r: r["player"])
    for result in unranked:
        output.append({
            "rank": None,
            "player": result["player"],
            "points": result["points"],
            "starts": result["starts"],
            "dropped": result["dropped"]
        })
    
    return output

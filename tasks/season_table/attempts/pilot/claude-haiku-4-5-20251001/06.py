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
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early = event_date <= half_until_date
        
        # Group results by place to handle ties
        place_groups = defaultdict(list)
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            place_groups[place].append(player)
        
        # Calculate points for each place group
        for place, players_at_place in place_groups.items():
            if place is None:
                # Disqualified
                for player in players_at_place:
                    player_results[player].append({
                        "day": event["day"],
                        "points": 0,
                        "is_dq": True,
                        "place": None
                    })
            else:
                # Get points for this place
                if place <= len(points_list):
                    base_points = points_list[place - 1]
                else:
                    base_points = 0
                
                # Share points among tied players
                num_tied = len(players_at_place)
                shared_points = base_points // num_tied  # Integer division for shared points
                
                # Apply half-season modifier
                if is_early:
                    shared_points = ceil(shared_points / 2)
                
                for player in players_at_place:
                    player_results[player].append({
                        "day": event["day"],
                        "points": shared_points,
                        "is_dq": False,
                        "place": place
                    })
    
    # Determine which results count for each player
    output_results = []
    
    for player in sorted(all_players):
        results = player_results[player]
        starts = len(results)
        
        # Separate DQs from other results
        dqs = [r for r in results if r["is_dq"]]
        non_dqs = [r for r in results if not r["is_dq"]]
        
        # Sort non-DQs by points (descending), then by date (later first)
        non_dqs.sort(key=lambda r: (-r["points"], datetime.strptime(r["day"], "%Y-%m-%d").date()), reverse=True)
        
        # Select results that count
        num_to_keep = best - len(dqs)
        counted_results = dqs + non_dqs[:max(0, num_to_keep)]
        dropped_results = non_dqs[max(0, num_to_keep):]
        
        # Calculate season points
        season_points = sum(r["points"] for r in counted_results)
        
        # Count first places (place == 1) among counted results
        first_places = sum(1 for r in counted_results if r["place"] == 1)
        
        # Sum all points (including dropped)
        all_points_sum = sum(r["points"] for r in results)
        
        # Get dropped days, sorted earliest first
        dropped_days = sorted([r["day"] for r in dropped_results])
        
        output_results.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "all_points_sum": all_points_sum,
            "is_ranked": starts >= min_starts
        })
    
    # Separate ranked and unranked
    ranked = [r for r in output_results if r["is_ranked"]]
    unranked = [r for r in output_results if not r["is_ranked"]]
    
    # Sort ranked by: points (desc), first_places (desc), all_points_sum (desc)
    ranked.sort(key=lambda r: (-r["points"], -r["first_places"], -r["all_points_sum"]))
    
    # Assign ranks
    final_output = []
    current_rank = 1
    for i, result in enumerate(ranked):
        if i > 0:
            prev = ranked[i - 1]
            if (prev["points"] != result["points"] or 
                prev["first_places"] != result["first_places"] or 
                prev["all_points_sum"] != result["all_points_sum"]):
                current_rank = i + 1
        
        final_output.append({
            "rank": current_rank,
            "player": result["player"],
            "points": result["points"],
            "starts": result["starts"],
            "dropped": result["dropped"]
        })
    
    # Add unranked players in alphabetical order
    unranked.sort(key=lambda r: r["player"])
    for result in unranked:
        final_output.append({
            "rank": None,
            "player": result["player"],
            "points": result["points"],
            "starts": result["starts"],
            "dropped": result["dropped"]
        })
    
    return final_output

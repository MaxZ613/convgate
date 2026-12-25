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
    all_players = set()
    
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early = event_date <= half_until_date
        
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            
            if place is None:
                # Disqualification: 0 points
                points = 0
                is_dq = True
            else:
                # Calculate points for this place
                # Find how many players share this place
                places_list = [r["place"] for r in event["results"] if r["place"] is not None]
                tied_count = places_list.count(place)
                
                # Sum points for all tied places
                place_idx = place - 1
                points_sum = 0
                for i in range(tied_count):
                    if place_idx + i < len(points_table):
                        points_sum += points_table[place_idx + i]
                
                points = points_sum // tied_count
                is_dq = False
            
            # Apply early season half points
            if is_early and not is_dq:
                points = ceil(points / 2)
            
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "points": points,
                "is_dq": is_dq,
                "place": place
            })
    
    # For each player, determine which results count
    player_scores = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        dqs = [r for r in results if r["is_dq"]]
        non_dqs = [r for r in results if not r["is_dq"]]
        
        # Sort non-dqs by points (descending), then by date (descending)
        non_dqs.sort(key=lambda r: (-r["points"], -r["date"].timestamp()))
        
        # Determine which results count
        counting_results = []
        counting_results.extend(dqs)  # All disqualifications count
        
        remaining_slots = best - len(dqs)
        if remaining_slots > 0:
            counting_results.extend(non_dqs[:remaining_slots])
        
        dropped = []
        for r in non_dqs[remaining_slots:]:
            dropped.append(r["day"])
        
        dropped.sort()
        
        # Calculate season points
        season_points = sum(r["points"] for r in counting_results)
        
        # Count first places (place == 1) among counting results
        first_places = sum(1 for r in counting_results if r["place"] == 1)
        
        # Sum all points (including dropped)
        total_points_all = sum(r["points"] for r in results)
        
        player_scores[player] = {
            "season_points": season_points,
            "first_places": first_places,
            "total_points_all": total_points_all,
            "starts": starts,
            "dropped": dropped
        }
    
    # Separate ranked and unranked
    ranked = []
    unranked = []
    
    for player in all_players:
        if player_scores[player]["starts"] >= min_starts:
            ranked.append(player)
        else:
            unranked.append(player)
    
    # Sort ranked players
    ranked.sort(key=lambda p: (
        -player_scores[p]["season_points"],
        -player_scores[p]["first_places"],
        -player_scores[p]["total_points_all"],
        p
    ))
    
    # Assign ranks
    result_list = []
    current_rank = 1
    for i, player in enumerate(ranked):
        if i > 0:
            prev = ranked[i-1]
            if (player_scores[player]["season_points"] != player_scores[prev]["season_points"] or
                player_scores[player]["first_places"] != player_scores[prev]["first_places"] or
                player_scores[player]["total_points_all"] != player_scores[prev]["total_points_all"]):
                current_rank = i + 1
        
        result_list.append({
            "rank": current_rank,
            "player": player,
            "points": player_scores[player]["season_points"],
            "starts": player_scores[player]["starts"],
            "dropped": player_scores[player]["dropped"]
        })
    
    # Add unranked players
    unranked.sort()
    for player in unranked:
        result_list.append({
            "rank": None,
            "player": player,
            "points": player_scores[player]["season_points"],
            "starts": player_scores[player]["starts"],
            "dropped": player_scores[player]["dropped"]
        })
    
    return result_list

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
        day = event["day"]
        event_date = datetime.strptime(day, "%Y-%m-%d").date()
        is_early = event_date <= half_until_date
        
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            
            if place is None:
                # Disqualification
                points = 0
                is_disq = True
            else:
                # Find points for this place
                if place <= len(points_list):
                    base_points = points_list[place - 1]
                else:
                    base_points = 0
                
                # Check for ties: count how many have same place
                tied_count = sum(1 for r in event["results"] if r["place"] == place)
                if tied_count > 1:
                    # Tied players share points
                    tied_places = [r["place"] for r in event["results"] if r["place"] == place]
                    tied_indices = [i for i, r in enumerate(event["results"]) if r["place"] == place]
                    total_tied_points = sum(points_list[p-1] if p <= len(points_list) else 0 for p in tied_places)
                    base_points = total_tied_points // tied_count
                
                points = base_points
                is_disq = False
            
            # Apply early season half points
            if is_early and not is_disq:
                points = ceil(points / 2)
            
            player_results[player].append({
                "day": day,
                "date": event_date,
                "points": points,
                "is_disq": is_disq,
                "place": place
            })
    
    # Determine which results count for each player
    player_counted = {}
    player_dropped = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        disqs = [r for r in results if r["is_disq"]]
        non_disqs = [r for r in results if not r["is_disq"]]
        
        # Sort non-disqs by points (descending) then by date (descending)
        non_disqs_sorted = sorted(non_disqs, key=lambda r: (-r["points"], -r["date"].toordinal()))
        
        # Count results: all disqs + best non-disqs
        num_to_count = min(best, len(disqs) + len(non_disqs))
        num_non_disqs_to_count = max(0, num_to_count - len(disqs))
        
        counted = disqs + non_disqs_sorted[:num_non_disqs_to_count]
        dropped = non_disqs_sorted[num_non_disqs_to_count:]
        
        player_counted[player] = counted
        player_dropped[player] = dropped
    
    # Calculate season points and stats
    player_stats = {}
    
    for player in all_players:
        counted = player_counted[player]
        dropped = player_dropped[player]
        starts = len(player_results[player])
        
        season_points = sum(r["points"] for r in counted)
        first_places = sum(1 for r in counted if r["place"] == 1)
        total_points = sum(r["points"] for r in player_results[player])
        
        player_stats[player] = {
            "points": season_points,
            "starts": starts,
            "first_places": first_places,
            "total_points": total_points,
            "dropped": sorted(dropped, key=lambda r: r["date"])
        }
    
    # Separate ranked and unranked players
    ranked_players = [p for p in all_players if player_stats[p]["starts"] >= min_starts]
    unranked_players = [p for p in all_players if player_stats[p]["starts"] < min_starts]
    
    # Sort ranked players
    ranked_players.sort(key=lambda p: (
        -player_stats[p]["points"],
        -player_stats[p]["first_places"],
        -player_stats[p]["total_points"],
        p
    ))
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for i, player in enumerate(ranked_players):
        stats = player_stats[player]
        key = (stats["points"], stats["first_places"], stats["total_points"])
        
        if key != prev_key:
            current_rank = i + 1
            prev_key = key
        
        result.append({
            "rank": current_rank,
            "player": player,
            "points": stats["points"],
            "starts": stats["starts"],
            "dropped": [r["day"] for r in stats["dropped"]]
        })
    
    # Add unranked players
    for player in sorted(unranked_players):
        stats = player_stats[player]
        result.append({
            "rank": None,
            "player": player,
            "points": stats["points"],
            "starts": stats["starts"],
            "dropped": [r["day"] for r in stats["dropped"]]
        })
    
    return result

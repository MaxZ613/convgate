import json
from datetime import datetime
from collections import defaultdict
from math import ceil

def solve(data):
    events = data["events"]
    points_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    # Parse dates
    half_until_date = datetime.strptime(half_until, "%Y-%m-%d").date()
    
    # Collect all results for each player
    player_results = defaultdict(list)
    all_players = set()
    
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        results = event["results"]
        
        for result in results:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            
            # Calculate points for this result
            if place is None:
                # Disqualified
                event_points = 0
                is_disq = True
            else:
                # Get points for this place
                place_idx = place - 1
                if place_idx < len(points_list):
                    base_points = points_list[place_idx]
                else:
                    base_points = 0
                
                # Check for ties - count how many players share this place
                tied_count = sum(1 for r in results if r["place"] == place)
                
                if tied_count > 1:
                    # Distribute points among tied players
                    tied_places = list(range(place, place + tied_count))
                    total_tied_points = sum(
                        points_list[p - 1] if p - 1 < len(points_list) else 0
                        for p in tied_places
                    )
                    base_points = total_tied_points // tied_count
                
                # Apply half points for early season
                if event_date <= half_until_date:
                    event_points = ceil(base_points / 2)
                else:
                    event_points = base_points
                
                is_disq = False
            
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "points": event_points,
                "place": place,
                "is_disq": is_disq
            })
    
    # Process each player's results
    player_data = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and other results
        disqs = [r for r in results if r["is_disq"]]
        other_results = [r for r in results if not r["is_disq"]]
        
        # Sort other results by points (desc) then by date (desc)
        other_results.sort(key=lambda x: (-x["points"], -x["date"].timestamp()))
        
        # Keep best results: all disqualifications + top other results
        num_other_to_keep = max(0, best - len(disqs))
        kept_results = disqs + other_results[:num_other_to_keep]
        dropped_results = other_results[num_other_to_keep:]
        
        # Calculate season points and stats
        season_points = sum(r["points"] for r in kept_results)
        first_places = sum(1 for r in kept_results if r["place"] == 1)
        total_points = sum(r["points"] for r in results)
        
        dropped_days = sorted([r["day"] for r in dropped_results])
        
        player_data[player] = {
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_points": total_points,
            "is_ranked": starts >= min_starts
        }
    
    # Rank players
    ranked_players = [p for p in all_players if player_data[p]["is_ranked"]]
    unranked_players = [p for p in all_players if not player_data[p]["is_ranked"]]
    
    # Sort ranked players
    ranked_players.sort(key=lambda p: (
        -player_data[p]["points"],
        -player_data[p]["first_places"],
        -player_data[p]["total_points"],
        p
    ))
    
    # Assign ranks
    rank_map = {}
    current_rank = 1
    for i, player in enumerate(ranked_players):
        if i > 0:
            prev_player = ranked_players[i - 1]
            if (player_data[player]["points"] != player_data[prev_player]["points"] or
                player_data[player]["first_places"] != player_data[prev_player]["first_places"] or
                player_data[player]["total_points"] != player_data[prev_player]["total_points"]):
                current_rank = i + 1
        rank_map[player] = current_rank
    
    # Sort unranked players alphabetically
    unranked_players.sort()
    
    # Build output
    result = []
    
    # Add ranked players
    for player in ranked_players:
        result.append({
            "rank": rank_map[player],
            "player": player,
            "points": player_data[player]["points"],
            "starts": player_data[player]["starts"],
            "dropped": player_data[player]["dropped"]
        })
    
    # Add unranked players
    for player in unranked_players:
        result.append({
            "rank": None,
            "player": player,
            "points": player_data[player]["points"],
            "starts": player_data[player]["starts"],
            "dropped": player_data[player]["dropped"]
        })
    
    return result

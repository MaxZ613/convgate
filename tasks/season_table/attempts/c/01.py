import json
from datetime import datetime
from collections import defaultdict
import math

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
                is_disq = False
                # Find points for this place
                # Handle ties: places that are tied share points
                tied_places = [r["place"] for r in results if r["place"] == place and r["place"] is not None]
                num_tied = len(tied_places)
                
                # Sum points for all tied places
                total_points = 0
                for i in range(num_tied):
                    tied_place = place + i
                    if tied_place <= len(points_list):
                        total_points += points_list[tied_place - 1]
                
                event_points = total_points // num_tied
            
            # Apply half-season modifier
            if event_date <= half_until_date and not is_disq:
                event_points = math.ceil(event_points / 2)
            
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "points": event_points,
                "is_disq": is_disq,
                "place": place
            })
    
    # Process each player's results
    player_data = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and regular results
        disqs = [r for r in results if r["is_disq"]]
        regular = [r for r in results if not r["is_disq"]]
        
        # Sort regular results by points (desc) then by date (desc)
        regular.sort(key=lambda x: (-x["points"], -x["date"].timestamp()))
        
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
        
        # Total points from all results (for tiebreaker)
        all_points = sum(r["points"] for r in results)
        
        # Dropped results sorted by date (earliest first)
        dropped_days = sorted([r["day"] for r in dropped_regular])
        
        player_data[player] = {
            "points": season_points,
            "starts": starts,
            "first_places": first_places,
            "all_points": all_points,
            "dropped": dropped_days
        }
    
    # Determine ranking
    ranked_players = [p for p in all_players if player_data[p]["starts"] >= min_starts]
    unranked_players = [p for p in all_players if player_data[p]["starts"] < min_starts]
    
    # Sort ranked players
    ranked_players.sort(key=lambda p: (
        -player_data[p]["points"],
        -player_data[p]["first_places"],
        -player_data[p]["all_points"],
        p  # alphabetical
    ))
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for i, player in enumerate(ranked_players):
        key = (player_data[player]["points"], player_data[player]["first_places"], player_data[player]["all_points"])
        if key != prev_key:
            current_rank = i + 1
            prev_key = key
        
        result.append({
            "rank": current_rank,
            "player": player,
            "points": player_data[player]["points"],
            "starts": player_data[player]["starts"],
            "dropped": player_data[player]["dropped"]
        })
    
    # Add unranked players (alphabetical)
    unranked_players.sort()
    for player in unranked_players:
        result.append({
            "rank": None,
            "player": player,
            "points": player_data[player]["points"],
            "starts": player_data[player]["starts"],
            "dropped": player_data[player]["dropped"]
        })
    
    return result

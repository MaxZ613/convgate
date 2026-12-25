import json
from datetime import datetime
from collections import defaultdict
from math import ceil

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
        
        # Group results by place to handle ties
        place_groups = defaultdict(list)
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            
            if place is None:
                # Disqualification
                player_results[player].append({
                    "day": event["day"],
                    "place": None,
                    "points": 0,
                    "is_early": is_early,
                    "is_disq": True
                })
            else:
                place_groups[place].append(player)
        
        # Calculate points for tied players
        for place in sorted(place_groups.keys()):
            tied_players = place_groups[place]
            num_tied = len(tied_players)
            
            # Get points for all places these tied players occupy
            if place - 1 < len(points_table):
                # Find how many places are occupied
                total_points = 0
                for i in range(num_tied):
                    idx = place - 1 + i
                    if idx < len(points_table):
                        total_points += points_table[idx]
                    # else: 0 points
                
                pts_per_player = total_points // num_tied
            else:
                pts_per_player = 0
            
            # Apply early season half points
            if is_early:
                pts_per_player = ceil(pts_per_player / 2)
            
            for player in tied_players:
                player_results[player].append({
                    "day": event["day"],
                    "place": place,
                    "points": pts_per_player,
                    "is_early": is_early,
                    "is_disq": False
                })
    
    # Process results for each player
    player_info = {}
    for player in all_players:
        results = player_results[player]
        
        # Separate disqualifications and other results
        disqs = [r for r in results if r["is_disq"]]
        others = [r for r in results if not r["is_disq"]]
        
        # Sort others by points (desc) then by day (desc)
        others.sort(key=lambda r: (-r["points"], datetime.strptime(r["day"], "%Y-%m-%d").date()), reverse=False)
        others.sort(key=lambda r: (-r["points"], datetime.strptime(r["day"], "%Y-%m-%d").date()), reverse=True)
        
        # Select results to count
        num_to_count = best - len(disqs)
        counted_others = others[:num_to_count] if num_to_count > 0 else []
        dropped_others = others[num_to_count:] if num_to_count > 0 else others
        
        counted = disqs + counted_others
        dropped = dropped_others
        
        season_points = sum(r["points"] for r in counted)
        total_points = sum(r["points"] for r in results)
        
        # Count first places in counted results
        first_places = sum(1 for r in counted if r["place"] == 1)
        
        dropped_days = sorted([r["day"] for r in dropped])
        
        player_info[player] = {
            "points": season_points,
            "starts": len(results),
            "dropped": dropped_days,
            "total_points": total_points,
            "first_places": first_places
        }
    
    # Determine ranking
    ranked_players = [p for p in all_players if player_info[p]["starts"] >= min_starts]
    unranked_players = [p for p in all_players if player_info[p]["starts"] < min_starts]
    
    # Sort ranked players
    ranked_players.sort(key=lambda p: (
        -player_info[p]["points"],
        -player_info[p]["first_places"],
        -player_info[p]["total_points"],
        p
    ))
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for i, player in enumerate(ranked_players):
        info = player_info[player]
        key = (info["points"], info["first_places"], info["total_points"])
        
        if key != prev_key:
            current_rank = i + 1
            prev_key = key
        
        result.append({
            "rank": current_rank,
            "player": player,
            "points": info["points"],
            "starts": info["starts"],
            "dropped": info["dropped"]
        })
    
    # Add unranked players
    for player in sorted(unranked_players):
        info = player_info[player]
        result.append({
            "rank": None,
            "player": player,
            "points": info["points"],
            "starts": info["starts"],
            "dropped": info["dropped"]
        })
    
    return result

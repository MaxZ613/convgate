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
        
        # Group results by place to handle ties
        place_groups = defaultdict(list)
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            place_groups[place].append(player)
        
        # Calculate points for each place group
        place_points = {}
        for place in sorted(place_groups.keys()):
            if place is None:
                place_points[None] = 0
            else:
                # Points for this place (0-indexed in points table)
                base_points = points_table[place - 1] if place - 1 < len(points_table) else 0
                # For ties, sum points of all tied places and divide
                num_tied = len(place_groups[place])
                shared_points = base_points
                # If there are ties, we need to sum the points for all places they occupy
                for i in range(num_tied - 1):
                    next_place_idx = place + i
                    if next_place_idx < len(points_table):
                        shared_points += points_table[next_place_idx]
                shared_points //= num_tied
                place_points[place] = shared_points
        
        # Recalculate for ties properly
        place_points = {}
        for place in sorted([p for p in place_groups.keys() if p is not None]):
            num_tied = len(place_groups[place])
            total = 0
            for i in range(num_tied):
                idx = place - 1 + i
                if idx < len(points_table):
                    total += points_table[idx]
            place_points[place] = total // num_tied
        place_points[None] = 0
        
        # Add results to player records
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            pts = place_points[place]
            
            # Apply half-season modifier
            if event_date <= half_until_date:
                pts = ceil(pts / 2)
            
            player_results[player].append({
                "date": event_date,
                "day_str": event["day"],
                "place": place,
                "points": pts,
                "is_disq": place is None
            })
    
    # Process each player's results
    final_results = []
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and regular results
        disqs = [r for r in results if r["is_disq"]]
        regular = [r for r in results if not r["is_disq"]]
        
        # Sort regular results by points (descending), then by date (descending)
        regular.sort(key=lambda r: (-r["points"], -r["date"].timestamp()))
        
        # Select which results count
        num_to_keep = best - len(disqs)
        num_to_keep = max(0, num_to_keep)
        
        kept_regular = regular[:num_to_keep]
        dropped_regular = regular[num_to_keep:]
        
        # All disqs are kept
        kept_results = kept_regular + disqs
        dropped_results = dropped_regular
        
        season_points = sum(r["points"] for r in kept_results)
        
        # Count first places (place == 1) in kept results
        first_places = sum(1 for r in kept_results if r["place"] == 1)
        
        # Total points across all results
        total_all_points = sum(r["points"] for r in results)
        
        # Sort dropped by date
        dropped_dates = sorted([r["day_str"] for r in dropped_results])
        
        ranked = starts >= min_starts
        
        final_results.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_dates,
            "first_places": first_places,
            "total_all_points": total_all_points,
            "ranked": ranked
        })
    
    # Separate ranked and unranked
    ranked_players = [r for r in final_results if r["ranked"]]
    unranked_players = [r for r in final_results if not r["ranked"]]
    
    # Sort ranked by points (desc), then first places (desc), then total points (desc)
    ranked_players.sort(
        key=lambda r: (-r["points"], -r["first_places"], -r["total_all_points"], r["player"])
    )
    
    # Assign ranks
    output = []
    current_rank = 1
    for i, player in enumerate(ranked_players):
        if i > 0:
            prev = ranked_players[i-1]
            if (player["points"] != prev["points"] or 
                player["first_places"] != prev["first_places"] or
                player["total_all_points"] != prev["total_all_points"]):
                current_rank = i + 1
        
        output.append({
            "rank": current_rank,
            "player": player["player"],
            "points": player["points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    # Add unranked players
    unranked_players.sort(key=lambda r: r["player"])
    for player in unranked_players:
        output.append({
            "rank": None,
            "player": player["player"],
            "points": player["points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    return output

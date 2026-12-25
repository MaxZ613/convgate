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
        is_early_season = event_date <= half_until_date
        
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
                        "date": event_date,
                        "points": 0,
                        "is_disqualified": True,
                        "place": None
                    })
            else:
                # Get points for this place
                if place <= len(points_table):
                    place_points = sum(points_table[place - 1:place])
                    # Average points among tied players
                    avg_points = place_points // len(players_at_place)
                else:
                    avg_points = 0
                
                # Apply early season half rule
                if is_early_season:
                    avg_points = ceil(avg_points / 2)
                
                for player in players_at_place:
                    player_results[player].append({
                        "day": event["day"],
                        "date": event_date,
                        "points": avg_points,
                        "is_disqualified": False,
                        "place": place
                    })
    
    # Calculate season points for each player
    output = []
    
    for player in sorted(all_players):
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and regular results
        disqualifications = [r for r in results if r["is_disqualified"]]
        regular_results = [r for r in results if not r["is_disqualified"]]
        
        # Sort regular results by points (desc), then by date (desc)
        regular_results.sort(key=lambda r: (-r["points"], -r["date"].timestamp()))
        
        # Select which results count
        num_disq = len(disqualifications)
        num_regular_to_keep = max(0, best - num_disq)
        
        kept_regular = regular_results[:num_regular_to_keep]
        dropped_regular = regular_results[num_regular_to_keep:]
        
        # Combine kept results
        kept_results = disqualifications + kept_regular
        
        # Calculate season points
        season_points = sum(r["points"] for r in kept_results)
        
        # Count first places (place == 1)
        first_places = sum(1 for r in kept_results if r["place"] == 1)
        
        # Calculate total points (all results, including dropped)
        total_points = sum(r["points"] for r in results)
        
        # Get dropped days, sorted earliest first
        dropped_days = sorted([r["day"] for r in dropped_regular])
        
        # Determine if ranked
        is_ranked = starts >= min_starts
        
        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "is_ranked": is_ranked,
            "first_places": first_places,
            "total_points": total_points
        })
    
    # Separate ranked and unranked
    ranked = [p for p in output if p["is_ranked"]]
    unranked = [p for p in output if not p["is_ranked"]]
    
    # Sort ranked by: points (desc), first_places (desc), total_points (desc), player name (asc)
    ranked.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_points"], p["player"]))
    
    # Sort unranked by player name
    unranked.sort(key=lambda p: p["player"])
    
    # Assign ranks
    result = []
    current_rank = 1
    
    for i, player_data in enumerate(ranked):
        if i > 0:
            prev = ranked[i - 1]
            if (player_data["points"] != prev["points"] or 
                player_data["first_places"] != prev["first_places"] or
                player_data["total_points"] != prev["total_points"]):
                current_rank = i + 1
        
        result.append({
            "rank": current_rank,
            "player": player_data["player"],
            "points": player_data["points"],
            "starts": player_data["starts"],
            "dropped": player_data["dropped"]
        })
    
    for player_data in unranked:
        result.append({
            "rank": None,
            "player": player_data["player"],
            "points": player_data["points"],
            "starts": player_data["starts"],
            "dropped": player_data["dropped"]
        })
    
    return result

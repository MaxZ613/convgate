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
    
    half_until_date = datetime.strptime(half_until, "%Y-%m-%d").date()
    
    # Collect all results for each player
    player_results = defaultdict(list)
    all_players = set()
    
    for event in events:
        event_day = datetime.strptime(event["day"], "%Y-%m-%d").date()
        is_early = event_day <= half_until_date
        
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
                # Get points for the range of places this group takes up
                group_size = len(place_groups[place])
                points_for_group = sum(
                    points_list[place - 1 + i] if place - 1 + i < len(points_list) else 0
                    for i in range(group_size)
                )
                points_per_player = points_for_group // group_size
                place_points[place] = points_per_player
        
        # Assign points to each player
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            pts = place_points[place]
            
            # Apply early season half points
            if is_early and place is not None:
                pts = ceil(pts / 2)
            
            is_disq = place is None
            player_results[player].append({
                "day": event_day,
                "day_str": event["day"],
                "points": pts,
                "is_disq": is_disq,
                "place": place
            })
    
    # Determine which results count for each player
    player_final = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications and other results
        disqs = [r for r in results if r["is_disq"]]
        others = [r for r in results if not r["is_disq"]]
        
        # Sort others by points (desc) then day (desc)
        others.sort(key=lambda r: (-r["points"], -r["day"].toordinal()))
        
        # Count results: all disqs + best of others
        num_other_results = max(0, best - len(disqs))
        counted_results = disqs + others[:num_other_results]
        dropped_results = others[num_other_results:]
        
        season_points = sum(r["points"] for r in counted_results)
        
        # Count first places among counted results
        first_places = sum(1 for r in counted_results if r["place"] == 1)
        
        # Sum all points (for tiebreaker)
        all_points = sum(r["points"] for r in results)
        
        dropped_days = sorted([r["day_str"] for r in dropped_results])
        
        player_final[player] = {
            "player": player,
            "points": season_points,
            "starts": starts,
            "first_places": first_places,
            "all_points": all_points,
            "dropped": dropped_days,
            "ranked": starts >= min_starts
        }
    
    # Separate ranked and unranked
    ranked = [p for p in player_final.values() if p["ranked"]]
    unranked = [p for p in player_final.values() if not p["ranked"]]
    
    # Sort ranked by: season points (desc), first places (desc), all points (desc), player name (asc)
    ranked.sort(key=lambda p: (-p["points"], -p["first_places"], -p["all_points"], p["player"]))
    
    # Assign ranks
    result_list = []
    current_rank = 1
    for i, player in enumerate(ranked):
        if i > 0:
            prev = ranked[i - 1]
            if (player["points"] != prev["points"] or 
                player["first_places"] != prev["first_places"] or 
                player["all_points"] != prev["all_points"]):
                current_rank = i + 1
        
        result_list.append({
            "rank": current_rank,
            "player": player["player"],
            "points": player["points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    # Sort unranked by player name
    unranked.sort(key=lambda p: p["player"])
    
    for player in unranked:
        result_list.append({
            "rank": None,
            "player": player["player"],
            "points": player["points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    return result_list

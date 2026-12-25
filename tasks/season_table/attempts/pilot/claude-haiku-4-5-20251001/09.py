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
        results = event["results"]
        
        # Group by place to handle ties
        place_groups = defaultdict(list)
        for result in results:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            place_groups[place].append((player, place, event["day"], event_date))
        
        # Calculate points for each result
        for place in sorted(place_groups.keys()):
            group = place_groups[place]
            
            if place is None:
                # Disqualifications get 0 points
                for player, _, day, event_date in group:
                    player_results[player].append({
                        "day": day,
                        "date": event_date,
                        "place": None,
                        "points": 0,
                        "is_disq": True
                    })
            else:
                # Get points for this place (0 if beyond table)
                place_idx = place - 1
                base_points = points_table[place_idx] if place_idx < len(points_table) else 0
                
                # Share points among tied players
                num_tied = len(group)
                shared_points = base_points // num_tied
                
                # Apply half-season modifier
                if event_date <= half_until_date:
                    shared_points = ceil(shared_points / 2)
                
                for player, _, day, event_date in group:
                    player_results[player].append({
                        "day": day,
                        "date": event_date,
                        "place": place,
                        "points": shared_points,
                        "is_disq": False
                    })
    
    # Calculate season points for each player
    player_info = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        disqs = [r for r in results if r["is_disq"]]
        non_disqs = [r for r in results if not r["is_disq"]]
        
        # Sort non-disqs by points (descending) then by date (later first)
        non_disqs_sorted = sorted(non_disqs, key=lambda r: (-r["points"], -r["date"].toordinal()))
        
        # Count results: all disqs + best of non-disqs
        num_to_count = max(0, best - len(disqs))
        counted_results = disqs + non_disqs_sorted[:num_to_count]
        dropped_results = non_disqs_sorted[num_to_count:]
        
        season_points = sum(r["points"] for r in counted_results)
        all_points = sum(r["points"] for r in results)
        
        # Count first places in counted results
        first_places = sum(1 for r in counted_results if r["place"] == 1)
        
        # Get dropped days (sorted by date)
        dropped_days = sorted([r["day"] for r in dropped_results], key=lambda d: datetime.strptime(d, "%Y-%m-%d").date())
        
        player_info[player] = {
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "all_points": all_points,
            "ranked": starts >= min_starts
        }
    
    # Separate ranked and unranked players
    ranked = [p for p in player_info.values() if p["ranked"]]
    unranked = [p for p in player_info.values() if not p["ranked"]]
    
    # Sort ranked by: season points (desc), first places (desc), all points (desc), name
    ranked.sort(key=lambda p: (-p["points"], -p["first_places"], -p["all_points"], p["player"]))
    
    # Assign ranks
    result = []
    current_rank = 1
    for i, player in enumerate(ranked):
        if i > 0:
            prev = ranked[i-1]
            if (prev["points"] != player["points"] or 
                prev["first_places"] != player["first_places"] or 
                prev["all_points"] != player["all_points"]):
                current_rank = i + 1
        
        result.append({
            "rank": current_rank,
            "player": player["player"],
            "points": player["points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    # Add unranked players sorted by name
    unranked.sort(key=lambda p: p["player"])
    for player in unranked:
        result.append({
            "rank": None,
            "player": player["player"],
            "points": player["points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    return result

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
        is_early = event_date <= half_until_date
        
        # Group results by place to handle ties
        place_groups = defaultdict(list)
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            place_groups[place].append(player)
        
        # Calculate points for each result
        for place, players_at_place in place_groups.items():
            if place is None:
                # Disqualified
                for player in players_at_place:
                    player_results[player].append({
                        "day": event["day"],
                        "points": 0,
                        "is_disq": True,
                        "place": None
                    })
            else:
                # Get points for this place
                if place <= len(points_list):
                    base_points = points_list[place - 1]
                else:
                    base_points = 0
                
                # Tie: share points among tied players
                tied_places = list(range(place, place + len(players_at_place)))
                tied_points = sum(
                    points_list[p - 1] if p <= len(points_list) else 0
                    for p in tied_places
                )
                shared_points = tied_points // len(players_at_place)
                
                # Apply early season half rule
                if is_early:
                    shared_points = -(-shared_points // 2)  # Round up
                
                for player in players_at_place:
                    player_results[player].append({
                        "day": event["day"],
                        "points": shared_points,
                        "is_disq": False,
                        "place": place
                    })
    
    # Process each player's results
    final_results = []
    
    for player in sorted(all_players):
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        disqs = [r for r in results if r["is_disq"]]
        non_disqs = [r for r in results if not r["is_disq"]]
        
        # Sort non-disqs by points (descending), then by day (descending)
        non_disqs.sort(key=lambda r: (-r["points"], -datetime.strptime(r["day"], "%Y-%m-%d").timestamp()))
        
        # Keep best results: all disqs + top remaining
        kept = disqs[:]
        remaining_slots = best - len(disqs)
        if remaining_slots > 0:
            kept.extend(non_disqs[:remaining_slots])
        
        dropped = non_disqs[remaining_slots:] if remaining_slots >= 0 else []
        
        # Calculate season points
        season_points = sum(r["points"] for r in kept)
        
        # Count first places (place == 1)
        first_places = sum(1 for r in kept if r["place"] == 1)
        
        # Total points from all results
        total_all_points = sum(r["points"] for r in results)
        
        # Get dropped days, sorted by date
        dropped_days = sorted([r["day"] for r in dropped])
        
        final_results.append({
            "player": player,
            "starts": starts,
            "season_points": season_points,
            "first_places": first_places,
            "total_all_points": total_all_points,
            "dropped": dropped_days
        })
    
    # Filter by min_starts and rank
    ranked = [r for r in final_results if r["starts"] >= min_starts]
    unranked = [r for r in final_results if r["starts"] < min_starts]
    
    # Sort ranked players
    ranked.sort(key=lambda r: (-r["season_points"], -r["first_places"], -r["total_all_points"], r["player"]))
    
    # Assign ranks (handle ties)
    output = []
    current_rank = 1
    for i, player in enumerate(ranked):
        if i > 0:
            prev = ranked[i - 1]
            if (player["season_points"] != prev["season_points"] or
                player["first_places"] != prev["first_places"] or
                player["total_all_points"] != prev["total_all_points"]):
                current_rank = i + 1
        
        output.append({
            "rank": current_rank,
            "player": player["player"],
            "points": player["season_points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    # Add unranked players in alphabetical order
    unranked.sort(key=lambda r: r["player"])
    for player in unranked:
        output.append({
            "rank": None,
            "player": player["player"],
            "points": player["season_points"],
            "starts": player["starts"],
            "dropped": player["dropped"]
        })
    
    return output

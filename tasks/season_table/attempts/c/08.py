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
    
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        for result in event["results"]:
            player = result["player"]
            place = result["place"]
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "place": place,
                "is_early": event_date <= half_until_date
            })
    
    # Calculate points for each result
    player_scores = {}
    
    for player, results in player_results.items():
        scored_results = []
        disqualifications = []
        
        for result in results:
            if result["place"] is None:
                # Disqualification
                disqualifications.append(result)
            else:
                place = result["place"]
                # Calculate base points for this place
                if place <= len(points_table):
                    base_points = points_table[place - 1]
                else:
                    base_points = 0
                
                # Apply early season half
                if result["is_early"]:
                    points_earned = ceil(base_points / 2)
                else:
                    points_earned = base_points
                
                scored_results.append({
                    "day": result["day"],
                    "date": result["date"],
                    "place": place,
                    "points": points_earned,
                    "is_early": result["is_early"]
                })
        
        # Determine which results count
        # Disqualifications always count (up to best results)
        results_to_keep = []
        
        # Add all disqualifications
        for disq in disqualifications:
            results_to_keep.append({
                "day": disq["day"],
                "date": disq["date"],
                "points": 0,
                "place": None,
                "is_disq": True
            })
        
        remaining_slots = best - len(results_to_keep)
        
        # Sort scored results by points (descending), then by date (descending)
        sorted_scored = sorted(scored_results, key=lambda x: (-x["points"], -x["date"].timestamp()))
        
        # Add best remaining scored results
        for result in sorted_scored[:remaining_slots]:
            results_to_keep.append({
                "day": result["day"],
                "date": result["date"],
                "points": result["points"],
                "place": result["place"],
                "is_disq": False
            })
        
        # Determine dropped results
        kept_days = {r["day"] for r in results_to_keep}
        dropped = [r["day"] for r in results if r.get("day") not in kept_days]
        dropped.sort()
        
        # Calculate season points
        season_points = sum(r["points"] for r in results_to_keep)
        
        # Count first places among kept results
        first_places = sum(1 for r in results_to_keep if r.get("place") == 1)
        
        # Calculate total points of all results
        all_points = sum(r["points"] if r["place"] is not None else 0 for r in results)
        
        player_scores[player] = {
            "season_points": season_points,
            "starts": len(results),
            "dropped": dropped,
            "first_places": first_places,
            "all_points": all_points
        }
    
    # Determine ranking
    ranked = []
    unranked = []
    
    for player, score in player_scores.items():
        if score["starts"] >= min_starts:
            ranked.append((player, score))
        else:
            unranked.append((player, score))
    
    # Sort ranked players
    ranked.sort(key=lambda x: (
        -x[1]["season_points"],
        -x[1]["first_places"],
        -x[1]["all_points"],
        x[0]  # alphabetical
    ))
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for i, (player, score) in enumerate(ranked):
        current_key = (
            score["season_points"],
            score["first_places"],
            score["all_points"]
        )
        
        if current_key != prev_key:
            current_rank = i + 1
            prev_key = current_key
        
        result.append({
            "rank": current_rank,
            "player": player,
            "points": score["season_points"],
            "starts": score["starts"],
            "dropped": score["dropped"]
        })
    
    # Add unranked players
    unranked.sort(key=lambda x: x[0])  # alphabetical
    for player, score in unranked:
        result.append({
            "rank": None,
            "player": player,
            "points": score["season_points"],
            "starts": score["starts"],
            "dropped": score["dropped"]
        })
    
    return result

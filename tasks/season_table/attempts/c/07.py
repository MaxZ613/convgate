import json
from datetime import datetime
from collections import defaultdict
import math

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
        
        for result in results:
            player = result["player"]
            place = result["place"]
            all_players.add(player)
            player_results[player].append({
                "day": event_date,
                "place": place,
                "is_early": event_date <= half_until_date
            })
    
    # Calculate points for each result
    def get_points_for_place(place, tied_count):
        if place is None or place > len(points_table):
            return 0
        # Sum points for tied places
        total_points = sum(points_table[place - 1 + i] for i in range(tied_count) if place - 1 + i < len(points_table))
        points_per_player = total_points // tied_count
        return points_per_player
    
    # For each event, group by place to find tied players
    event_info = {}
    for event in events:
        event_date = datetime.strptime(event["day"], "%Y-%m-%d").date()
        event_info[event_date] = event["results"]
    
    def calculate_event_points(player, event_date):
        event_results = event_info[event_date]
        player_result = None
        for r in event_results:
            if r["player"] == player:
                player_result = r
                break
        
        if player_result is None:
            return 0
        
        place = player_result["place"]
        if place is None:
            return 0
        
        # Count tied players at this place
        tied_count = sum(1 for r in event_results if r["place"] == place)
        
        points = get_points_for_place(place, tied_count)
        
        # Apply half season rule
        is_early = event_date <= half_until_date
        if is_early:
            points = math.ceil(points / 2)
        
        return points
    
    # Build results with calculated points
    for player in player_results:
        for result in player_results[player]:
            result["points"] = calculate_event_points(player, result["day"])
    
    # Determine which results count
    player_season_data = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        disqs = [r for r in results if r["place"] is None]
        non_disqs = [r for r in results if r["place"] is not None]
        
        # Sort non_disqs by points (desc) then by day (desc for tiebreak)
        non_disqs_sorted = sorted(non_disqs, key=lambda x: (-x["points"], -x["day"].toordinal()))
        
        # Count results: disqs + top non_disqs
        results_to_count = disqs + non_disqs_sorted[:max(0, best - len(disqs))]
        dropped = non_disqs_sorted[max(0, best - len(disqs)):]
        
        season_points = sum(r["points"] for r in results_to_count)
        
        # Count first places (place == 1) in results that count
        first_places = sum(1 for r in results_to_count if r["place"] == 1)
        
        # Total points of all results
        total_all_points = sum(r["points"] for r in results)
        
        dropped_days = sorted([r["day"].strftime("%Y-%m-%d") for r in dropped])
        
        player_season_data[player] = {
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_all_points": total_all_points
        }
    
    # Rank players
    ranked_players = [p for p in all_players if player_season_data[p]["starts"] >= min_starts]
    ranked_players.sort(key=lambda p: (
        -player_season_data[p]["points"],
        -player_season_data[p]["first_places"],
        -player_season_data[p]["total_all_points"],
        p
    ))
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for idx, player in enumerate(ranked_players):
        data_key = (
            player_season_data[player]["points"],
            player_season_data[player]["first_places"],
            player_season_data[player]["total_all_points"]
        )
        
        if prev_key != data_key:
            current_rank = idx + 1
        
        prev_key = data_key
        
        result.append({
            "rank": current_rank,
            "player": player,
            "points": player_season_data[player]["points"],
            "starts": player_season_data[player]["starts"],
            "dropped": player_season_data[player]["dropped"]
        })
    
    # Add unranked players
    unranked_players = sorted([p for p in all_players if p not in ranked_players])
    for player in unranked_players:
        result.append({
            "rank": None,
            "player": player,
            "points": player_season_data[player]["points"],
            "starts": player_season_data[player]["starts"],
            "dropped": player_season_data[player]["dropped"]
        })
    
    return result

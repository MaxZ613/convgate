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
            
            # Calculate points for this result
            if place is None:
                # Disqualified
                event_points = 0
                is_dq = True
            else:
                is_dq = False
                # Get points for this place
                if place <= len(points_table):
                    base_points = points_table[place - 1]
                else:
                    base_points = 0
                
                # Check for ties - need to find how many players share this place
                tied_count = sum(1 for r in results if r["place"] == place)
                
                if tied_count > 1:
                    # Share points among tied players
                    tied_points_sum = 0
                    for tied_place_idx in range(place - 1, min(place - 1 + tied_count, len(points_table))):
                        tied_points_sum += points_table[tied_place_idx]
                    event_points = tied_points_sum // tied_count
                else:
                    event_points = base_points
                
                # Apply half points for early season
                if event_date <= half_until_date:
                    event_points = math.ceil(event_points / 2)
            
            player_results[player].append({
                "day": event["day"],
                "date": event_date,
                "points": event_points,
                "place": place,
                "is_dq": is_dq
            })
    
    # For each player, determine which results count
    player_season_data = {}
    
    for player in all_players:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from other results
        dqs = [r for r in results if r["is_dq"]]
        others = [r for r in results if not r["is_dq"]]
        
        # Sort others by points (descending), then by date (descending)
        others.sort(key=lambda r: (-r["points"], -r["date"].timestamp()))
        
        # Determine which results count
        counting_results = []
        dropped_results = []
        
        # All DQs count
        counting_results.extend(dqs)
        
        # From others, take the best ones
        remaining_slots = best - len(dqs)
        if remaining_slots > 0:
            counting_results.extend(others[:remaining_slots])
            dropped_results.extend(others[remaining_slots:])
        else:
            dropped_results.extend(others)
        
        # Calculate season points
        season_points = sum(r["points"] for r in counting_results)
        
        # Count first places among counting results
        first_places = sum(1 for r in counting_results if r["place"] == 1)
        
        # Sum all points (for tiebreaker)
        all_points_sum = sum(r["points"] for r in results)
        
        # Get dropped days
        dropped_days = sorted([r["day"] for r in dropped_results])
        
        player_season_data[player] = {
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "all_points_sum": all_points_sum,
            "is_ranked": starts >= min_starts
        }
    
    # Rank players
    ranked_players = [p for p in all_players if player_season_data[p]["is_ranked"]]
    unranked_players = [p for p in all_players if not player_season_data[p]["is_ranked"]]
    
    # Sort ranked players
    ranked_players.sort(key=lambda p: (
        -player_season_data[p]["points"],
        -player_season_data[p]["first_places"],
        -player_season_data[p]["all_points_sum"],
        p
    ))
    
    # Assign ranks
    player_rank = {}
    current_rank = 1
    for i, player in enumerate(ranked_players):
        if i > 0:
            prev_player = ranked_players[i - 1]
            if (player_season_data[player]["points"] != player_season_data[prev_player]["points"] or
                player_season_data[player]["first_places"] != player_season_data[prev_player]["first_places"] or
                player_season_data[player]["all_points_sum"] != player_season_data[prev_player]["all_points_sum"]):
                current_rank = i + 1
        player_rank[player] = current_rank
    
    # Build output
    result = []
    
    # Add ranked players
    for player in ranked_players:
        result.append({
            "rank": player_rank[player],
            "player": player,
            "points": player_season_data[player]["points"],
            "starts": player_season_data[player]["starts"],
            "dropped": player_season_data[player]["dropped"]
        })
    
    # Add unranked players (alphabetically)
    unranked_players.sort()
    for player in unranked_players:
        result.append({
            "rank": None,
            "player": player,
            "points": player_season_data[player]["points"],
            "starts": player_season_data[player]["starts"],
            "dropped": player_season_data[player]["dropped"]
        })
    
    return result

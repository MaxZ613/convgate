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
    
    # Parse dates
    half_until_date = datetime.strptime(half_until, "%Y-%m-%d").date()
    
    # Collect all player results
    player_results = defaultdict(list)  # player -> [(day, place, points_earned), ...]
    
    for event in events:
        day = event["day"]
        event_date = datetime.strptime(day, "%Y-%m-%d").date()
        is_early = event_date <= half_until_date
        
        results = event["results"]
        
        # Group by place to handle ties
        place_to_players = defaultdict(list)
        for result in results:
            player = result["player"]
            place = result["place"]
            if place is not None:
                place_to_players[place].append(player)
            else:
                # Disqualified
                player_results[player].append((day, None, 0, is_early))
        
        # Assign points for tied places
        for place in sorted(place_to_players.keys()):
            players_at_place = place_to_players[place]
            num_tied = len(players_at_place)
            
            # Points for all places from place to place+num_tied-1
            total_points = 0
            for p in range(place, place + num_tied):
                if p - 1 < len(points_table):
                    total_points += points_table[p - 1]
            
            points_per_player = total_points // num_tied
            
            for player in players_at_place:
                player_results[player].append((day, place, points_per_player, is_early))
    
    # Calculate points for each player
    player_data = {}
    
    for player in player_results:
        results = player_results[player]
        starts = len(results)
        
        # Separate disqualifications from regular results
        disqs = []
        regular_results = []
        
        for day, place, pts, is_early in results:
            if place is None:
                disqs.append((day, pts, is_early))
            else:
                regular_results.append((day, place, pts, is_early))
        
        # Apply half-season multiplier and sort
        disqs_scored = [(day, 0 if not is_early else 0) for day, pts, is_early in disqs]
        regular_scored = []
        for day, place, pts, is_early in regular_results:
            if is_early:
                pts = ceil(pts / 2)
            regular_scored.append((day, place, pts))
        
        # Select results to count
        num_to_select = best - len(disqs)
        
        # Sort regular results by points (descending), then by day (descending for tiebreak)
        regular_scored_sorted = sorted(regular_scored, key=lambda x: (-x[2], -datetime.strptime(x[0], "%Y-%m-%d").timestamp()))
        
        # Select top num_to_select results
        selected_regular = regular_scored_sorted[:num_to_select]
        selected_days = {x[0] for x in selected_regular}
        dropped_regular = [x for x in regular_scored if x[0] not in selected_days]
        
        # Combine selected results
        all_selected = selected_regular + [(day, None, 0) for day, _, _ in disqs]
        season_points = sum(pts for _, _, pts in all_selected)
        
        # Count first places among selected results
        first_places = sum(1 for day, place, pts in selected_regular if place == 1)
        
        # Total points of all results (for tiebreaker)
        all_points = sum(pts for _, _, pts in regular_scored) + sum(pts for day, _, _ in disqs)
        
        # Dropped days
        dropped_days = sorted([x[0] for x in dropped_regular])
        
        player_data[player] = {
            "starts": starts,
            "season_points": season_points,
            "first_places": first_places,
            "all_points": all_points,
            "dropped": dropped_days
        }
    
    # Rank players
    ranked = []
    unranked = []
    
    for player in sorted(player_data.keys()):
        pdata = player_data[player]
        if pdata["starts"] >= min_starts:
            ranked.append((
                -pdata["season_points"],
                -pdata["first_places"],
                -pdata["all_points"],
                player
            ))
        else:
            unranked.append(player)
    
    ranked.sort()
    
    # Assign ranks
    result = []
    current_rank = 1
    prev_key = None
    
    for key in ranked:
        rank_key = (key[0], key[1], key[2])
        if prev_key is not None and rank_key != prev_key:
            current_rank = len(result) + 1
        prev_key = rank_key
        
        player = key[3]
        pdata = player_data[player]
        result.append({
            "rank": current_rank,
            "player": player,
            "points": pdata["season_points"],
            "starts": pdata["starts"],
            "dropped": pdata["dropped"]
        })
    
    for player in sorted(unranked):
        pdata = player_data[player]
        result.append({
            "rank": None,
            "player": player,
            "points": pdata["season_points"],
            "starts": pdata["starts"],
            "dropped": pdata["dropped"]
        })
    
    return result

import json
from math import ceil
from datetime import date

def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    # For each player, collect their results
    # result: {day, points_earned, is_disq, place}
    player_results = {}  # player -> list of result dicts
    
    for event in events:
        day = event["day"]
        results = event["results"]
        is_early = day <= half_until
        
        # Group by place to handle ties
        place_groups = {}  # place -> list of players
        disq_players = []
        
        for r in results:
            player = r["player"]
            place = r["place"]
            if place is None:
                disq_players.append(player)
            else:
                if place not in place_groups:
                    place_groups[place] = []
                place_groups[place].append(player)
        
        # Compute points for each place group
        for place, players in place_groups.items():
            n = len(players)
            # They occupy places: place, place+1, ..., place+n-1
            total_pts = 0
            for i in range(n):
                idx = place - 1 + i  # 0-based index
                if idx < len(points_table):
                    total_pts += points_table[idx]
            each_pts = total_pts // n  # floor division
            
            if is_early:
                # half, rounded up
                each_pts = ceil(each_pts / 2)
            
            for player in players:
                if player not in player_results:
                    player_results[player] = []
                player_results[player].append({
                    "day": day,
                    "points": each_pts,
                    "is_disq": False,
                    "place": place
                })
        
        # Disqualified players get 0 points
        for player in disq_players:
            if player not in player_results:
                player_results[player] = []
            player_results[player].append({
                "day": day,
                "points": 0,
                "is_disq": True,
                "place": None
            })
    
    output = []
    
    for player, results in player_results.items():
        starts = len(results)
        
        # Separate disqualifications and normal results
        disq_results = [r for r in results if r["is_disq"]]
        normal_results = [r for r in results if not r["is_disq"]]
        
        num_disq = len(disq_results)
        
        # Best results after disqualifications
        remaining_best = best - num_disq
        
        # Sort normal results: by points desc, then by day desc (later day first)
        normal_sorted = sorted(normal_results, key=lambda r: (r["points"], r["day"]), reverse=True)
        
        if remaining_best <= 0:
            # All normal results are dropped
            counting = list(disq_results)
            dropped = list(normal_results)
        else:
            counting_normal = normal_sorted[:remaining_best]
            dropped_normal = normal_sorted[remaining_best:]
            counting = list(disq_results) + counting_normal
            dropped = dropped_normal
        
        season_points = sum(r["points"] for r in counting)
        
        # For ranking tiebreakers:
        # 1. Number of first places among counting results
        first_places = sum(1 for r in counting if r["place"] == 1)
        
        # 2. Sum of ALL results' points (including dropped)
        total_all_points = sum(r["points"] for r in results)
        
        # Dropped days, earliest first
        dropped_days = sorted(r["day"] for r in dropped)
        
        # Rank eligibility
        eligible = starts >= min_starts
        
        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "eligible": eligible,
            "first_places": first_places,
            "total_all_points": total_all_points
        })
    
    # Assign ranks to eligible players
    # Sort eligible by: season_points desc, first_places desc, total_all_points desc
    eligible_players = [p for p in output if p["eligible"]]
    ineligible_players = [p for p in output if not p["eligible"]]
    
    eligible_players.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_all_points"], p["player"]))
    
    # Assign ranks with ties
    rank = 1
    for i, p in enumerate(eligible_players):
        if i == 0:
            p["rank"] = rank
        else:
            prev = eligible_players[i-1]
            if (p["points"] == prev["points"] and 
                p["first_places"] == prev["first_places"] and 
                p["total_all_points"] == prev["total_all_points"]):
                p["rank"] = prev["rank"]
            else:
                p["rank"] = i + 1
        rank = p["rank"]
    
    ineligible_players.sort(key=lambda p: p["player"])
    for p in ineligible_players:
        p["rank"] = None
    
    # Build output - ranked first (by rank, then alpha), then unranked (alpha)
    # eligible_players already sorted by rank then alpha
    final = []
    for p in eligible_players:
        final.append({
            "rank": p["rank"],
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })
    for p in ineligible_players:
        final.append({
            "rank": None,
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })
    
    return final

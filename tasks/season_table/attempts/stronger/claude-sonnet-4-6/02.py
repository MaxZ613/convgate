import math
from datetime import date

def solve(data):
    events = data["events"]
    points_table = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    
    # Parse half_until date for comparison
    # We'll compare as strings since YYYY-MM-DD format is lexicographically comparable
    
    # For each player, collect their results
    # result: {day, points_earned, is_disqualified, place}
    
    player_results = {}  # player -> list of {day, pts, is_dq, place}
    
    for event in events:
        day = event["day"]
        results = event["results"]
        is_early = day <= half_until
        
        # Group by place to handle ties
        # First, build place -> list of players
        from collections import defaultdict
        place_groups = defaultdict(list)
        dq_players = []
        
        for r in results:
            if r["place"] is None:
                dq_players.append(r["player"])
            else:
                place_groups[r["place"]].append(r["player"])
        
        # For each place group, compute points
        for place, players in place_groups.items():
            # Places taken: place, place+1, ..., place+len(players)-1
            total_pts = 0
            for i in range(len(players)):
                p = place + i
                if p - 1 < len(points_table):
                    total_pts += points_table[p - 1]
            shared_pts = total_pts // len(players)
            # Apply early season halving (round up)
            if is_early:
                shared_pts = math.ceil(shared_pts / 2)
            for player in players:
                if player not in player_results:
                    player_results[player] = []
                player_results[player].append({
                    "day": day,
                    "pts": shared_pts,
                    "is_dq": False,
                    "place": place
                })
        
        # DQ players get 0 points
        for player in dq_players:
            if player not in player_results:
                player_results[player] = []
            player_results[player].append({
                "day": day,
                "pts": 0,
                "is_dq": True,
                "place": None
            })
    
    # For each player, determine which results count
    output = []
    
    for player, results in player_results.items():
        starts = len(results)
        
        # Separate DQ and non-DQ results
        dq_results = [r for r in results if r["is_dq"]]
        non_dq_results = [r for r in results if not r["is_dq"]]
        
        # DQs always count, use up slots
        dq_count = len(dq_results)
        remaining_best = best - dq_count
        # remaining_best can be negative if more DQs than best, but DQs still all count
        remaining_best = max(0, remaining_best)
        
        # Sort non-DQ results: by points desc, then by day desc (later day counts first for equal points)
        non_dq_sorted = sorted(non_dq_results, key=lambda r: (r["pts"], r["day"]), reverse=True)
        
        counting_non_dq = non_dq_sorted[:remaining_best]
        dropped_non_dq = non_dq_sorted[remaining_best:]
        
        # Season points
        season_points = sum(r["pts"] for r in dq_results) + sum(r["pts"] for r in counting_non_dq)
        # DQ points are 0, so just sum counting non-dq
        season_points = sum(r["pts"] for r in counting_non_dq)
        
        # Total points (including dropped, excluding nothing)
        total_points_all = sum(r["pts"] for r in non_dq_results)  # DQ are 0 anyway
        
        # Dropped days
        dropped_days = sorted(r["day"] for r in dropped_non_dq)
        
        # First places among counting results
        counting_all = dq_results + counting_non_dq
        first_places = sum(1 for r in counting_all if r["place"] == 1)
        
        # Ranking eligibility
        ranked = starts >= min_starts
        
        output.append({
            "player": player,
            "points": season_points,
            "starts": starts,
            "dropped": dropped_days,
            "first_places": first_places,
            "total_points_all": total_points_all,
            "ranked": ranked,
        })
    
    # Sort ranked players, then unranked
    ranked_players = [p for p in output if p["ranked"]]
    unranked_players = [p for p in output if not p["ranked"]]
    
    # Sort ranked: by points desc, first_places desc, total_points_all desc, then alphabetical
    ranked_players.sort(key=lambda p: (-p["points"], -p["first_places"], -p["total_points_all"], p["player"]))
    
    # Assign ranks
    rank = 1
    for i, p in enumerate(ranked_players):
        if i == 0:
            p["rank"] = 1
        else:
            prev = ranked_players[i-1]
            if (p["points"] == prev["points"] and 
                p["first_places"] == prev["first_places"] and 
                p["total_points_all"] == prev["total_points_all"]):
                p["rank"] = prev["rank"]
            else:
                p["rank"] = i + 1
    
    unranked_players.sort(key=lambda p: p["player"])
    
    result = []
    for p in ranked_players + unranked_players:
        result.append({
            "rank": p.get("rank", None),
            "player": p["player"],
            "points": p["points"],
            "starts": p["starts"],
            "dropped": p["dropped"]
        })
    
    return result

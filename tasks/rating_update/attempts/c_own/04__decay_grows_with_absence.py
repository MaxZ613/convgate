import json
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    players_list = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor = data["floor"]
    
    # Initialize player state
    players = {}
    for p in players_list:
        players[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected_games": [],  # for unrated players
            "last_period_played": 0  # -1 means never
        }
    
    # Process each period
    for period_idx, period in enumerate(periods):
        # Determine which games are rated for each player pair
        pair_games = defaultdict(list)
        for game in period:
            a, b = game["a"], game["b"]
            pair = tuple(sorted([a, b]))
            if not game["forfeit"]:
                pair_games[pair].append(game)
        
        # Track who plays in this period
        played_in_period = set()
        
        # Process games
        for game in period:
            a, b = game["a"], game["b"]
            winner = game["winner"]
            forfeit = game["forfeit"]
            
            # Check if forfeited
            if forfeit:
                if winner:
                    played_in_period.add(winner)
                continue
            
            # Mark both as played (if not forfeited, both participate)
            played_in_period.add(a)
            played_in_period.add(b)
            
            # Check pair limit
            pair = tuple(sorted([a, b]))
            if [g is game for g in pair_games[pair]].index(True) >= pair_limit:
                continue
            
            # Check if both have ratings at start of period
            a_has_rating = players[a]["rating"] is not None
            b_has_rating = players[b]["rating"] is not None
            
            if not (a_has_rating and b_has_rating):
                # Collect for unrated players
                if not a_has_rating:
                    opp_rating = players[b]["rating"]
                    if opp_rating is not None:
                        if winner == a:
                            worth = opp_rating + 400
                        elif winner == b:
                            worth = opp_rating - 400
                        else:
                            worth = opp_rating
                        players[a]["collected_games"].append(worth)
                
                if not b_has_rating:
                    opp_rating = players[a]["rating"]
                    if opp_rating is not None:
                        if winner == b:
                            worth = opp_rating + 400
                        elif winner == a:
                            worth = opp_rating - 400
                        else:
                            worth = opp_rating
                        players[b]["collected_games"].append(worth)
                continue
            
            # This is a rated game between two rated players
            rating_a = players[a]["rating"]
            rating_b = players[b]["rating"]
            
            # Calculate scores
            if winner == a:
                score_a = 1000
                score_b = 0
            elif winner == b:
                score_a = 0
                score_b = 1000
            else:
                score_a = 500
                score_b = 500
            
            # Calculate expected scores
            rating_diff = max(-400, min(400, rating_a - rating_b))
            expected_a = 500 + rating_diff
            expected_b = 500 - rating_diff
            
            # Update score differences
            if "score_diff" not in players[a]:
                players[a]["score_diff"] = 0
            if "score_diff" not in players[b]:
                players[b]["score_diff"] = 0
            
            players[a]["score_diff"] += score_a - expected_a
            players[b]["score_diff"] += score_b - expected_b
            
            # Track rated games count
            if "rated_games" not in players[a]:
                players[a]["rated_games"] = 0
            if "rated_games" not in players[b]:
                players[b]["rated_games"] = 0
            
            players[a]["rated_games"] += 1
            players[b]["rated_games"] += 1
        
        # Update ratings for rated players
        for name in players:
            p = players[name]
            if p["rating"] is not None:
                # Calculate decay for inactivity
                if name not in played_in_period:
                    p["last_period_played"] += 1
                else:
                    p["last_period_played"] = 0
                
                # Apply decay
                if p["last_period_played"] > grace:
                    decay_amount = decay * (p["last_period_played"] - grace)
                    p["rating"] = min(p["rating"], max(p["rating"] - decay_amount, floor))
                
                # Apply rating change from games
                if "score_diff" in p:
                    is_top = p["peak"] is not None and p["peak"] >= top
                    is_new = p["games"] < new_until
                    
                    if is_top:
                        factor = 10
                    elif is_new:
                        factor = 40
                    else:
                        factor = 20
                    
                    change = Decimal(p["score_diff"] * factor) / Decimal(1000)
                    change_rounded = int(change.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                    p["rating"] += change_rounded
                    
                    # Update peak
                    if p["rating"] > p["peak"]:
                        p["peak"] = p["rating"]
                    
                    # Add to games
                    p["games"] += p["rated_games"]
                
                # Clean up
                if "score_diff" in p:
                    del p["score_diff"]
                if "rated_games" in p:
                    del p["rated_games"]
        
        # Give rating to players with enough collected games
        for name in players:
            p = players[name]
            if p["rating"] is None and len(p["collected_games"]) >= min_games:
                avg = sum(p["collected_games"]) // len(p["collected_games"])
                p["rating"] = avg
                p["peak"] = avg
                p["games"] = len(p["collected_games"])
                p["collected_games"] = []
    
    # Sort output
    rated = []
    unrated = []
    
    for name in sorted(players.keys()):
        p = players[name]
        entry = {"name": name, "rating": p["rating"], "peak": p["peak"], "games": p["games"] if p["rating"] is not None else len(p["collected_games"])}
        
        if p["rating"] is not None:
            rated.append(entry)
        else:
            unrated.append(entry)
    
    # Sort rated by rating desc, games asc, name asc
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    
    return rated + unrated

import json
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict

def solve(data):
    players_data = {p["name"]: p for p in data["players"]}
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor = data["floor"]
    
    # Initialize player states
    players = {}
    for p in data["players"]:
        players[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": []  # For unrated players
        }
    
    # Track periods since last play for decay
    periods_inactive = defaultdict(int)
    
    for period_idx, period_games in enumerate(periods):
        # Find who plays in this period
        played_in_period = set()
        for game in period_games:
            if game["forfeit"]:
                played_in_period.add(game["winner"])
            else:
                played_in_period.add(game["a"])
                played_in_period.add(game["b"])
        
        # Apply decay to unplayed rated players
        for name in players:
            if players[name]["rating"] is not None:
                if name not in played_in_period:
                    periods_inactive[name] += 1
                else:
                    periods_inactive[name] = 0
                
                # Decay after grace periods
                if periods_inactive[name] > grace:
                    decay_amount = decay * (periods_inactive[name] - grace)
                    new_rating = max(players[name]["rating"] - decay_amount, floor)
                    players[name]["rating"] = new_rating
        
        # Count games per pair
        pair_games = defaultdict(list)
        for game in period_games:
            if game["forfeit"]:
                continue
            a, b = game["a"], game["b"]
            pair = tuple(sorted([a, b]))
            pair_games[pair].append(game)
        
        # Process games
        player_scores = defaultdict(lambda: {"score": 0, "count": 0})
        unrated_scores = defaultdict(list)
        
        for game in period_games:
            a, b = game["a"], game["b"]
            
            # Skip forfeited games for rating purposes
            if game["forfeit"]:
                continue
            
            # Check pair limit
            pair = tuple(sorted([a, b]))
            if len([g for g in pair_games[pair] if g == game or pair_games[pair].index(g) < pair_games[pair].index(game)]) > pair_limit:
                continue
            
            a_rated = players[a]["rating"] is not None
            b_rated = players[b]["rating"] is not None
            
            # Both unrated: skip
            if not a_rated and not b_rated:
                continue
            
            # At least one rated
            if a_rated and b_rated:
                # Score for a
                if game["winner"] == a:
                    actual_a = 1000
                elif game["winner"] == b:
                    actual_a = 0
                else:
                    actual_a = 500
                
                rating_diff = min(400, max(-400, players[a]["rating"] - players[b]["rating"]))
                expected_a = 500 + rating_diff
                player_scores[a]["score"] += actual_a - expected_a
                player_scores[a]["count"] += 1
                
                # Score for b
                actual_b = 1000 - actual_a if actual_a != 500 else 500
                expected_b = 500 - rating_diff
                player_scores[b]["score"] += actual_b - expected_b
                player_scores[b]["count"] += 1
            else:
                # One rated, one unrated
                rated = a if a_rated else b
                unrated = b if a_rated else a
                
                if game["winner"] == rated:
                    value = players[rated]["rating"] + 400
                elif game["winner"] == unrated:
                    value = players[rated]["rating"] - 400
                else:
                    value = players[rated]["rating"]
                
                unrated_scores[unrated].append(value)
        
        # Update rated players
        for name in players:
            if players[name]["rating"] is not None and name in player_scores:
                score_sum = player_scores[name]["score"]
                
                is_top = players[name]["peak"] is not None and players[name]["peak"] >= top
                is_new = players[name]["games"] < new_until and not is_top
                
                factor = 10 if is_top else (40 if is_new else 20)
                
                change = Decimal(score_sum) * Decimal(factor) / Decimal(1000)
                change_rounded = int(change.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                
                players[name]["rating"] += change_rounded
                players[name]["games"] += player_scores[name]["count"]
                
                if players[name]["rating"] > players[name]["peak"]:
                    players[name]["peak"] = players[name]["rating"]
        
        # Assign rating to new players
        for name in players:
            if players[name]["rating"] is None and name in unrated_scores:
                players[name]["collected"].extend(unrated_scores[name])
                
                if len(players[name]["collected"]) >= min_games:
                    avg = sum(players[name]["collected"]) // len(players[name]["collected"])
                    players[name]["rating"] = avg
                    players[name]["peak"] = avg
                    players[name]["games"] = len(players[name]["collected"])
    
    # Format output
    rated = []
    unrated = []
    
    for name, state in players.items():
        if state["rating"] is not None:
            rated.append({
                "name": name,
                "rating": state["rating"],
                "peak": state["peak"],
                "games": state["games"]
            })
        else:
            unrated.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(state["collected"])
            })
    
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated.sort(key=lambda x: x["name"])
    
    return rated + unrated

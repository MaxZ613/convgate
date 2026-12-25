import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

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
    
    # Initialize player state
    players = {}
    for p in data["players"]:
        players[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected_games": [],  # for unrated players
            "last_played_period": -1 if p["rating"] is not None else None
        }
    
    # Process each period
    for period_idx, period in enumerate(periods):
        # Track which players play this period and pair counts
        played_this_period = set()
        pair_counts = defaultdict(int)
        
        # First pass: identify rated games and who plays
        rated_games = []
        for game in period:
            a, b = game["a"], game["b"]
            winner = game["winner"]
            forfeit = game["forfeit"]
            
            # Mark as played (forfeit counts for winner only)
            if forfeit:
                played_this_period.add(winner)
            else:
                played_this_period.add(a)
                played_this_period.add(b)
            
            # Check if game is rated
            if forfeit:
                continue  # Forfeited games not rated
            
            rating_a = players[a]["rating"]
            rating_b = players[b]["rating"]
            
            if rating_a is None and rating_b is None:
                continue  # Both unrated, not rated
            
            pair_key = tuple(sorted([a, b]))
            if pair_counts[pair_key] >= pair_limit:
                continue  # Exceeded pair limit
            
            pair_counts[pair_key] += 1
            rated_games.append((a, b, winner))
        
        # Apply decay to players not playing
        for name in players:
            if players[name]["rating"] is not None:
                if name not in played_this_period:
                    if players[name]["last_played_period"] == -1:
                        players[name]["last_played_period"] = -1
                    periods_inactive = period_idx - players[name]["last_played_period"]
                    if periods_inactive > grace:
                        decay_amount = decay * (periods_inactive - grace)
                        players[name]["rating"] = min(players[name]["rating"], max(players[name]["rating"] - decay_amount, floor))
                else:
                    players[name]["last_played_period"] = period_idx
        
        # Process rated games
        player_period_scores = defaultdict(lambda: {"score": 0, "expected": 0, "games": 0})
        
        for a, b, winner in rated_games:
            rating_a = players[a]["rating"]
            rating_b = players[b]["rating"]
            
            # Handle unrated players collecting games
            if rating_a is None:
                if rating_b is not None:
                    worth = rating_b + (400 if winner == a else -400 if winner == b else 0)
                    players[a]["collected_games"].append(worth)
                continue
            
            if rating_b is None:
                if rating_a is not None:
                    worth = rating_a + (400 if winner == b else -400 if winner == a else 0)
                    players[b]["collected_games"].append(worth)
                continue
            
            # Both rated
            diff = max(-400, min(400, rating_a - rating_b))
            expected_a = 500 + diff
            expected_b = 500 - diff
            
            if winner == a:
                score_a, score_b = 1000, 0
            elif winner == b:
                score_a, score_b = 0, 1000
            else:
                score_a, score_b = 500, 500
            
            player_period_scores[a]["score"] += score_a
            player_period_scores[a]["expected"] += expected_a
            player_period_scores[a]["games"] += 1
            
            player_period_scores[b]["score"] += score_b
            player_period_scores[b]["expected"] += expected_b
            player_period_scores[b]["games"] += 1
        
        # Update ratings
        for name in player_period_scores:
            if players[name]["rating"] is not None:
                score = player_period_scores[name]["score"]
                expected = player_period_scores[name]["expected"]
                games_count = player_period_scores[name]["games"]
                
                is_top = players[name]["peak"] is not None and players[name]["peak"] >= top
                is_new = players[name]["games"] < new_until
                
                if is_top:
                    factor = 10
                elif is_new:
                    factor = 40
                else:
                    factor = 20
                
                change_decimal = Decimal(score - expected) * Decimal(factor) / Decimal(1000)
                change = int(change_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                
                players[name]["rating"] += change
                players[name]["games"] += games_count
                
                if players[name]["peak"] is None or players[name]["rating"] > players[name]["peak"]:
                    players[name]["peak"] = players[name]["rating"]
        
        # Assign ratings to unrated players
        for name in players:
            if players[name]["rating"] is None and len(players[name]["collected_games"]) >= min_games:
                avg = sum(players[name]["collected_games"]) // len(players[name]["collected_games"])
                players[name]["rating"] = avg
                players[name]["peak"] = avg
                players[name]["games"] = len(players[name]["collected_games"])
                players[name]["last_played_period"] = period_idx
                players[name]["collected_games"] = []
    
    # Build output
    rated = []
    unrated = []
    
    for name in players:
        p = players[name]
        if p["rating"] is not None:
            rated.append({
                "name": name,
                "rating": p["rating"],
                "peak": p["peak"],
                "games": p["games"]
            })
        else:
            unrated.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(p["collected_games"])
            })
    
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated.sort(key=lambda x: x["name"])
    
    return rated + unrated

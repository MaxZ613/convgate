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
    
    # Initialize player states
    players = {}
    for p in data["players"]:
        players[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected_games": [],
            "last_played_period": -1 if p["rating"] is not None else None
        }
    
    # Process each period
    for period_idx, period in enumerate(periods):
        # Track who played this period
        played_this_period = set()
        
        # Count games between pairs
        pair_counts = defaultdict(int)
        
        # First pass: identify rated games and count pairs
        rated_games = []
        for game in period:
            a, b = game["a"], game["b"]
            winner = game["winner"]
            forfeit = game["forfeit"]
            
            # Check if game is rated
            if forfeit:
                # Forfeited games are not rated
                if winner:
                    played_this_period.add(winner)
                continue
            
            a_has_rating = players[a]["rating"] is not None
            b_has_rating = players[b]["rating"] is not None
            
            if not a_has_rating and not b_has_rating:
                # Both have no rating, not rated
                played_this_period.add(a)
                played_this_period.add(b)
                continue
            
            # Check pair limit
            pair_key = tuple(sorted([a, b]))
            if pair_counts[pair_key] >= pair_limit:
                continue
            
            pair_counts[pair_key] += 1
            rated_games.append((a, b, winner))
            played_this_period.add(a)
            played_this_period.add(b)
        
        # Process rated games for players with ratings
        score_diffs = defaultdict(int)
        for a, b, winner in rated_games:
            a_rating = players[a]["rating"]
            b_rating = players[b]["rating"]
            
            if a_rating is not None and b_rating is not None:
                # Both have ratings
                rating_diff = min(400, max(-400, a_rating - b_rating))
                expected_a = 500 + rating_diff
                
                if winner == a:
                    actual_a = 1000
                elif winner == b:
                    actual_a = 0
                else:
                    actual_a = 500
                
                score_diffs[a] += actual_a - expected_a
                score_diffs[b] += (1000 - actual_a) - (1000 - expected_a)
            
            elif a_rating is not None:
                # Only a has rating
                if winner == b:
                    worth = a_rating
                    worth += 400
                else:
                    worth = a_rating
                    worth -= 400 if winner is not None else 0
                players[b]["collected_games"].append(worth)
            
            elif b_rating is not None:
                # Only b has rating
                if winner == a:
                    worth = b_rating + 400
                else:
                    worth = b_rating - (400 if winner is not None else 0)
                players[a]["collected_games"].append(worth)
        
        # Update ratings for players with ratings
        for name in score_diffs:
            if players[name]["rating"] is not None:
                factor = 10 if (players[name]["peak"] is not None and players[name]["peak"] >= top) else (40 if players[name]["games"] < new_until else 20)
                change = int((Decimal(score_diffs[name] * factor) / Decimal(1000)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
                players[name]["rating"] += change
                players[name]["peak"] = max(players[name]["peak"], players[name]["rating"])
                players[name]["last_played_period"] = period_idx
        
        # Add games to game count for rated games
        for a, b, winner in rated_games:
            if players[a]["rating"] is not None and players[b]["rating"] is not None:
                players[a]["games"] += 1
                players[b]["games"] += 1
        
        # Check for players getting their first rating
        for name in players:
            if players[name]["rating"] is None and len(players[name]["collected_games"]) >= min_games:
                avg = sum(players[name]["collected_games"]) // len(players[name]["collected_games"])
                players[name]["rating"] = avg
                players[name]["peak"] = avg
                players[name]["games"] = len(players[name]["collected_games"])
                players[name]["collected_games"] = []
                players[name]["last_played_period"] = period_idx
        
        # Apply decay for players not playing
        for name in players:
            if players[name]["rating"] is not None:
                if name not in played_this_period:
                    if players[name]["last_played_period"] is None:
                        players[name]["last_played_period"] = -1
                    periods_inactive = period_idx - players[name]["last_played_period"]
                    if periods_inactive > grace:
                        decay_amount = decay * (periods_inactive - grace)
                        players[name]["rating"] = min(players[name]["rating"], max(floor, players[name]["rating"] - decay_amount))
                else:
                    players[name]["last_played_period"] = period_idx
    
    # Format output
    rated = []
    unrated = []
    
    for name, p in players.items():
        if p["rating"] is not None:
            rated.append({"name": name, "rating": p["rating"], "peak": p["peak"], "games": p["games"]})
        else:
            unrated.append({"name": name, "rating": None, "peak": None, "games": len(p["collected_games"])})
    
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated.sort(key=lambda x: x["name"])
    
    return rated + unrated

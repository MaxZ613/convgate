import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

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
            "unrated_games": [],  # For players without rating
            "last_period_played": None,
        }
    
    # Process each period
    for period_idx, period_games in enumerate(periods):
        # Track which players play in this period
        played_in_period = set()
        
        # Group games by player pair to enforce pair_limit
        pair_games = defaultdict(list)
        for game in period_games:
            a, b = game["a"], game["b"]
            pair_key = tuple(sorted([a, b]))
            pair_games[pair_key].append(game)
        for some in pair_games.values():
            some.sort(key=lambda g: g["forfeit"])
        
        # Process games
        player_scores = defaultdict(lambda: {"score": 0, "expected": 0, "games": 0})
        
        for pair_key, games_in_pair in pair_games.items():
            for game_idx, game in enumerate(games_in_pair):
                a, b = game["a"], game["b"]
                winner = game["winner"]
                forfeit = game["forfeit"]
                
                # Forfeited games are not rated
                if forfeit:
                    # Winner played, loser didn't
                    played_in_period.add(winner)
                    continue
                
                # Mark players as having played
                played_in_period.add(a)
                played_in_period.add(b)
                
                # Skip if both have no rating
                if players[a]["rating"] is None and players[b]["rating"] is None:
                    continue
                
                # Skip if pair_limit exceeded
                if game_idx >= pair_limit:
                    continue
                
                # This is a rated game
                a_rating = players[a]["rating"]
                b_rating = players[b]["rating"]
                
                # If one player has no rating, handle differently
                if a_rating is None or b_rating is None:
                    if a_rating is None:
                        # a has no rating, b does
                        worth = b_rating + (400 if winner == a else (-400 if winner == b else 0))
                        players[a]["unrated_games"].append(worth)
                    else:
                        # b has no rating, a does
                        worth = a_rating + (400 if winner == b else (-400 if winner == a else 0))
                        players[b]["unrated_games"].append(worth)
                else:
                    # Both have ratings
                    if winner == a:
                        a_score = 1000
                        b_score = 0
                    elif winner == b:
                        a_score = 0
                        b_score = 1000
                    else:
                        a_score = 500
                        b_score = 500
                    
                    # Expected scores
                    rating_diff_a = min(400, max(-400, a_rating - b_rating))
                    rating_diff_b = -rating_diff_a
                    
                    expected_a = 500 + rating_diff_a
                    expected_b = 500 + rating_diff_b
                    
                    player_scores[a]["score"] += a_score
                    player_scores[a]["expected"] += expected_a
                    player_scores[a]["games"] += 1
                    
                    player_scores[b]["score"] += b_score
                    player_scores[b]["expected"] += expected_b
                    player_scores[b]["games"] += 1
        
        # Update ratings for players with ratings
        for player_name in players:
            p = players[player_name]
            if p["rating"] is not None:
                if player_name in player_scores:
                    diff = player_scores[player_name]["score"] - player_scores[player_name]["expected"]
                    
                    # Determine factor
                    is_top = p["peak"] >= top
                    is_new = p["games"] < new_until
                    
                    if is_top:
                        factor = 10
                    elif is_new:
                        factor = 40
                    else:
                        factor = 20
                    
                    # Calculate rating change
                    change_decimal = Decimal(diff) * Decimal(factor) / Decimal(1000)
                    change = int(change_decimal.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                    
                    p["rating"] += change
                    p["games"] += player_scores[player_name]["games"]
                    p["peak"] = max(p["peak"], p["rating"])
                
                # Handle inactivity decay
                if player_name not in played_in_period:
                    if p["last_period_played"] is None:
                        p["last_period_played"] = period_idx - 1
                    
                    periods_inactive = period_idx - p["last_period_played"] - 1
                    if periods_inactive >= grace:
                        decay_periods = periods_inactive - grace
                        decay_amount = decay_periods * decay
                        p["rating"] = min(p["rating"], max(p["rating"] - decay_amount, floor))
                else:
                    p["last_period_played"] = period_idx
        
        # Assign ratings to players with enough unrated games
        for player_name in players:
            p = players[player_name]
            if p["rating"] is None and len(p["unrated_games"]) >= min_games:
                avg_rating = sum(p["unrated_games"]) // len(p["unrated_games"])
                p["rating"] = avg_rating
                p["peak"] = avg_rating
                p["games"] = len(p["unrated_games"])
                p["unrated_games"] = []
    
    # Build output
    rated = []
    unrated = []
    
    for name, p in players.items():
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
                "games": len(p["unrated_games"])
            })
    
    # Sort rated: by rating desc, then games asc, then name asc
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    
    # Sort unrated: by name asc
    unrated.sort(key=lambda x: x["name"])
    
    return rated + unrated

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
    
    # Initialize player state
    players = {}
    for p in data["players"]:
        players[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected_games": [],  # for players without rating
            "last_period_played": -1,  # track last period with play
        }
    
    # Process each period
    for period_idx, games in enumerate(periods):
        # Count games per pair in this period
        pair_counts = defaultdict(int)
        
        # First pass: identify rated games and update pair counts
        rated_games = []
        for game in games:
            a, b = game["a"], game["b"]
            if game["forfeit"]:
                # Only winner takes part in a forfeit
                players[game["winner"]]["last_period_played"] = period_idx
                continue
            
            # Both players play in a non-forfeit game
            players[a]["last_period_played"] = period_idx
            players[b]["last_period_played"] = period_idx
            
            # Check if game is rated
            pair = tuple(sorted([a, b]))
            if pair_counts[pair] >= pair_limit:
                continue
            
            a_rating = players[a]["rating"]
            b_rating = players[b]["rating"]
            
            # Not rated if both have no rating
            if a_rating is None and b_rating is None:
                continue
            
            pair_counts[pair] += 1
            rated_games.append(game)
        
        # Process rated games for players with ratings
        player_scores = defaultdict(lambda: {"score": 0, "count": 0})
        
        for game in rated_games:
            a, b = game["a"], game["b"]
            a_rating = players[a]["rating"]
            b_rating = players[b]["rating"]
            winner = game["winner"]
            
            # Handle players without rating
            if a_rating is None:
                if b_rating is not None:
                    worth = b_rating + (400 if winner == a else -400 if winner == b else 0)
                    players[a]["collected_games"].append(worth)
                continue
            
            if b_rating is None:
                if a_rating is not None:
                    worth = a_rating + (400 if winner == b else -400 if winner == a else 0)
                    players[b]["collected_games"].append(worth)
                continue
            
            # Both have ratings
            if winner == a:
                a_score, b_score = 1000, 0
            elif winner == b:
                a_score, b_score = 0, 1000
            else:
                a_score, b_score = 500, 500
            
            # Calculate expected scores
            rating_diff_a = max(-400, min(400, a_rating - b_rating))
            rating_diff_b = -rating_diff_a
            
            expected_a = 500 + rating_diff_a
            expected_b = 500 + rating_diff_b
            
            player_scores[a]["score"] += a_score - expected_a
            player_scores[a]["count"] += 1
            player_scores[b]["score"] += b_score - expected_b
            player_scores[b]["count"] += 1
        
        # Update ratings for players with ratings
        for player_name, stats in player_scores.items():
            if stats["count"] == 0:
                continue
            
            current_rating = players[player_name]["rating"]
            peak = players[player_name]["peak"]
            games_count = players[player_name]["games"]
            
            # Determine factor
            if peak is not None and peak >= top:
                factor = 10
            elif games_count < new_until:
                factor = 40
            else:
                factor = 20
            
            # Calculate rating change
            change = Decimal(stats["score"]) * Decimal(factor) / Decimal(1000)
            change = int(change.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            
            new_rating = current_rating + change
            players[player_name]["rating"] = new_rating
            players[player_name]["games"] += stats["count"]
            
            if peak is None or new_rating > peak:
                players[player_name]["peak"] = new_rating
        
        # Handle inactivity decay
        for player_name, state in players.items():
            if state["rating"] is None:
                continue
            
            periods_inactive = period_idx - state["last_period_played"]
            if periods_inactive > grace:
                decay_amount = decay * (periods_inactive - grace)
                new_rating = min(state["rating"], max(floor, state["rating"] - decay_amount))
                players[player_name]["rating"] = new_rating
        
        # Assign ratings to players with enough collected games
        for player_name, state in players.items():
            if state["rating"] is not None:
                continue
            
            if len(state["collected_games"]) >= min_games:
                avg_rating = sum(state["collected_games"]) // len(state["collected_games"])
                players[player_name]["rating"] = avg_rating
                players[player_name]["peak"] = avg_rating
                players[player_name]["games"] = len(state["collected_games"])
                state["collected_games"] = []
    
    # Build output
    rated_players = []
    unrated_players = []
    
    for name, state in players.items():
        if state["rating"] is not None:
            rated_players.append({
                "name": name,
                "rating": state["rating"],
                "peak": state["peak"],
                "games": state["games"],
            })
        else:
            unrated_players.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(state["collected_games"]),
            })
    
    # Sort rated players
    rated_players.sort(key=lambda p: (-p["rating"], p["games"], p["name"]))
    
    # Sort unrated players
    unrated_players.sort(key=lambda p: p["name"])
    
    result = rated_players + unrated_players
    return result

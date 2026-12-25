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
            "unrated_games": [],  # For players without rating
            "last_period_played": -1  # Track when they last played
        }
    
    # Process each period
    for period_idx, period in enumerate(periods):
        # Find who plays this period
        played_this_period = set()
        
        # Count games per pair
        pair_games = defaultdict(list)
        for game in period:
            a, b = game["a"], game["b"]
            pair = tuple(sorted([a, b]))
            pair_games[pair].append(game)
            if not game["forfeit"]:
                played_this_period.add(a)
                played_this_period.add(b)
            else:
                # Forfeit counts as played for winner only
                played_this_period.add(game["winner"])
        
        begin = {n: q["rating"] for n, q in players.items()}
        # Determine which games are rated
        rated_games = defaultdict(list)
        for pair, games in pair_games.items():
            a, b = pair
            count = 0
            for game in games:
                if game["forfeit"]:
                    continue
                # Check if both have ratings at start of period
                if players[a]["rating"] is None or players[b]["rating"] is None:
                    if players[a]["rating"] is None and players[b]["rating"] is None:
                        continue
                
                if count < pair_limit:
                    rated_games[pair].append(game)
                    count += 1
        
        # Update players with ratings
        for player_name in players:
            player = players[player_name]
            
            if player["rating"] is None:
                continue
            
            # Collect games for this player this period
            player_games = []
            for pair, games in rated_games.items():
                a, b = pair
                if player_name not in pair:
                    continue
                for game in games:
                    opponent = b if a == player_name else a
                    if players[opponent]["rating"] is None:
                        continue
                    player_games.append((game, opponent))
            
            # Calculate rating change
            score_sum = 0
            for game, opponent in player_games:
                opp_rating = players[opponent]["rating"]
                player_rating = player["rating"]
                
                # Clamp rating difference
                diff = player_rating - opp_rating
                diff = max(-400, min(400, diff))
                
                expected = 500 + diff
                
                if game["winner"] == player_name:
                    actual = 1000
                elif game["winner"] is None:
                    actual = 500
                else:
                    actual = 0
                
                score_sum += actual - expected
            
            if player_games:
                # Determine factor
                if player["peak"] is not None and player["peak"] >= top:
                    factor = 10
                elif player["games"] < new_until:
                    factor = 40
                else:
                    factor = 20
                
                # Calculate change
                change = Decimal(score_sum) * Decimal(factor) / Decimal(1000)
                change = int(change.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                
                player["rating"] += change
                player["games"] += len(player_games)
                
                if player["peak"] is None or player["rating"] > player["peak"]:
                    player["peak"] = player["rating"]
            
            # Mark as played if any game this period
            if any(pair[0] == player_name or pair[1] == player_name for pair in rated_games.keys()) or player_name in played_this_period:
                player["last_period_played"] = period_idx
        
        # Handle unrated players
        for pair, games in rated_games.items():
            a, b = pair
            for game in games:
                for player_name, opponent_name in [(a, b), (b, a)]:
                    if players[player_name]["rating"] is not None:
                        continue
                    
                    opp_rating = begin[opponent_name]
                    if opp_rating is None:
                        continue
                    
                    value = opp_rating
                    if game["winner"] == player_name:
                        value += 400
                    elif game["winner"] is not None:
                        value -= 400
                    
                    players[player_name]["unrated_games"].append(value)
        
        # Give ratings to players with enough games
        for player_name in players:
            player = players[player_name]
            if player["rating"] is not None:
                continue
            if len(player["unrated_games"]) >= min_games:
                rating = sum(player["unrated_games"]) // len(player["unrated_games"])
                player["rating"] = rating
                player["peak"] = rating
                player["games"] = len(player["unrated_games"])
                player["unrated_games"] = []
                player["last_period_played"] = period_idx
        
        # Handle decay for inactive players
        for player_name in players:
            player = players[player_name]
            if player["rating"] is None or player["rating"] <= floor:
                continue
            
            if player_name not in played_this_period:
                periods_inactive = period_idx - player["last_period_played"]
                if periods_inactive > grace:
                    player["rating"] = max(player["rating"] - decay, floor)
    
    # Build output
    rated = []
    unrated = []
    
    for name in players:
        p = players[name]
        if p["rating"] is not None:
            rated.append({"name": name, "rating": p["rating"], "peak": p["peak"], "games": p["games"]})
        else:
            unrated.append({"name": name, "rating": None, "peak": None, "games": len(p["unrated_games"])})
    
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated.sort(key=lambda x: x["name"])
    
    return rated + unrated

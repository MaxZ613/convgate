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
    ratings = {p["name"]: p["rating"] for p in data["players"]}
    peaks = {p["name"]: p["peak"] for p in data["players"]}
    games = {p["name"]: p["games"] for p in data["players"]}
    
    # Track unrated games for players without ratings
    unrated_games = defaultdict(list)
    
    # Track last participation period for decay calculation
    last_played = {p["name"]: -1 for p in data["players"]}
    
    for period_idx, period in enumerate(periods):
        # Count games per player pair to enforce pair_limit
        pair_games = defaultdict(int)
        
        # First pass: identify rated games and count pair games
        rated_games = []
        for game in period:
            a, b = game["a"], game["b"]
            if game["forfeit"]:
                continue
            
            # Check if both players have ratings
            both_rated = ratings[a] is not None and ratings[b] is not None
            if ratings[a] is None and ratings[b] is None:
                continue
            
            pair_key = tuple(sorted([a, b]))
            if pair_games[pair_key] < pair_limit:
                rated_games.append(game)
                pair_games[pair_key] += 1
        
        # Track who played in this period
        played_this_period = set()
        
        # Process games
        game_results = defaultdict(list)
        for game in period:
            a, b = game["a"], game["b"]
            winner = game["winner"]
            
            if game["forfeit"]:
                # Forfeits don't count as rated, but winner played
                played_this_period.add(winner)
                continue
            
            both_rated = ratings[a] is not None and ratings[b] is not None
            
            if both_rated:
                pair_key = tuple(sorted([a, b]))
                if pair_games[pair_key] > 0:
                    # This is a rated game
                    game_results[(a, b)].append((winner, True))
                    played_this_period.add(a)
                    played_this_period.add(b)
                    pair_games[pair_key] -= 1
                else:
                    # Over pair limit
                    played_this_period.add(a)
                    played_this_period.add(b)
            else:
                # At least one player unrated
                played_this_period.add(a)
                played_this_period.add(b)
                pair_key = tuple(sorted([a, b]))
                if pair_games[pair_key] <= 0:
                    continue
                pair_games[pair_key] -= 1
                if ratings[a] is None and ratings[b] is not None:
                    unrated_games[a].append({"opponent_rating": ratings[b], "winner": winner, "player": a})
                elif ratings[b] is None and ratings[a] is not None:
                    unrated_games[b].append({"opponent_rating": ratings[a], "winner": winner, "player": b})
        
        start = dict(ratings)
        # Update ratings for rated players
        for player in ratings:
            if ratings[player] is None:
                continue
            
            # Calculate rating change
            score_diff = 0
            player_games_count = 0
            
            for (a, b), game_list in game_results.items():
                if a == player:
                    opp = b
                elif b == player:
                    opp = a
                else:
                    continue
                
                for winner, is_rated in game_list:
                    if ratings[opp] is None:
                        continue
                    
                    if winner == player:
                        score = 1000
                    elif winner is None:
                        score = 500
                    else:
                        score = 0
                    
                    rating_diff = start[player] - start[opp]
                    rating_diff = max(-400, min(400, rating_diff))
                    expected_score = 500 + rating_diff
                    
                    score_diff += score - expected_score
                    player_games_count += 1
            
            # Determine factor
            if peaks[player] is not None and peaks[player] >= top:
                factor = 10
            elif games[player] < new_until:
                factor = 40
            else:
                factor = 20
            
            # Calculate rating change
            if player_games_count > 0:
                change = Decimal(score_diff) * Decimal(factor) / Decimal(1000)
                change = int(change.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                ratings[player] += change
            
            # Update peak
            if peaks[player] is None:
                peaks[player] = ratings[player]
            else:
                peaks[player] = max(peaks[player], ratings[player])
            
            # Add games count
            games[player] += player_games_count
            
            # Update last played
            if player in played_this_period:
                last_played[player] = period_idx
        
        # Handle decay for inactive players
        for player in ratings:
            if ratings[player] is None:
                continue
            
            periods_inactive = period_idx - last_played[player]
            if periods_inactive > grace:
                decay_amount = decay * (periods_inactive - grace)
                ratings[player] = min(ratings[player], max(floor, ratings[player] - decay_amount))
        
        # Give ratings to players with enough unrated games
        for player in list(unrated_games.keys()):
            if ratings[player] is not None:
                continue
            
            if len(unrated_games[player]) >= min_games:
                total_worth = 0
                for game in unrated_games[player]:
                    worth = game["opponent_rating"]
                    if game["winner"] == player:
                        worth += 400
                    elif game["winner"] is not None:
                        worth -= 400
                    total_worth += worth
                
                new_rating = total_worth // len(unrated_games[player])
                ratings[player] = new_rating
                peaks[player] = new_rating
                games[player] = len(unrated_games[player])
                last_played[player] = period_idx
                del unrated_games[player]
    
    # Build output
    rated_players = []
    unrated_players = []
    
    for name in ratings:
        if ratings[name] is not None:
            rated_players.append({
                "name": name,
                "rating": ratings[name],
                "peak": peaks[name],
                "games": games[name]
            })
        else:
            unrated_players.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(unrated_games.get(name, []))
            })
    
    # Sort rated players
    rated_players.sort(key=lambda p: (-p["rating"], p["games"], p["name"]))
    
    # Sort unrated players
    unrated_players.sort(key=lambda p: p["name"])
    
    return rated_players + unrated_players

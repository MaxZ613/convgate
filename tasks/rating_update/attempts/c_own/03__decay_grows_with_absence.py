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
    ratings = {p["name"]: p["rating"] for p in data["players"]}
    peaks = {p["name"]: p["peak"] for p in data["players"]}
    games_played = {p["name"]: p["games"] for p in data["players"]}
    unrated_games = defaultdict(list)  # For players without rating
    last_played = {p["name"]: -1 for p in data["players"]}  # Last period player participated
    
    for period_idx, period in enumerate(periods):
        # Track games per player pair in this period
        pair_games = defaultdict(int)
        
        # First pass: collect rated games
        rated_games = []
        participated = set()
        
        for game in period:
            a, b = game["a"], game["b"]
            forfeit = game["forfeit"]
            winner = game["winner"]
            
            # Mark participation
            if forfeit:
                if winner == a:
                    participated.add(a)
                else:
                    participated.add(b)
            else:
                participated.add(a)
                participated.add(b)
            
            # Check if game is rated
            if forfeit:
                continue
            
            # Both must have ratings or both must not have ratings for unrated scenario
            a_has_rating = ratings[a] is not None
            b_has_rating = ratings[b] is not None
            
            if not a_has_rating and not b_has_rating:
                continue
            
            # Check pair limit
            pair_key = tuple(sorted([a, b]))
            if pair_games[pair_key] >= pair_limit:
                continue
            
            pair_games[pair_key] += 1
            rated_games.append(game)
        
        for player in participated:
            last_played[player] = period_idx
        # Process rated games
        player_scores = defaultdict(lambda: {"score": 0, "count": 0})
        
        for game in rated_games:
            a, b = game["a"], game["b"]
            winner = game["winner"]
            
            a_rating = ratings[a]
            b_rating = ratings[b]
            
            # If one player has no rating, game doesn't affect ratings
            if a_rating is None or b_rating is None:
                # Collect for unrated player
                if a_rating is None:
                    score = b_rating + (400 if a == winner else (-400 if winner == b else 0))
                    unrated_games[a].append(score)
                if b_rating is None:
                    score = a_rating + (400 if b == winner else (-400 if winner == a else 0))
                    unrated_games[b].append(score)
                continue
            
            # Both have ratings - calculate rating change
            for player, opponent in [(a, b), (b, a)]:
                player_rating = ratings[player]
                opp_rating = ratings[opponent]
                
                # Actual score
                if player == winner:
                    actual = 1000
                elif winner is None:
                    actual = 500
                else:
                    actual = 0
                
                # Expected score
                rating_diff = min(400, max(-400, player_rating - opp_rating))
                expected = 500 + rating_diff
                
                player_scores[player]["score"] += actual - expected
                player_scores[player]["count"] += 1
                last_played[player] = period_idx
        
        # Update ratings for players with ratings
        for player in ratings:
            if ratings[player] is None:
                continue
            
            # Apply rating change if played
            if player in player_scores and player_scores[player]["count"] > 0:
                # Determine factor
                if peaks[player] is not None and peaks[player] >= top:
                    factor = 10
                elif games_played[player] < new_until:
                    factor = 40
                else:
                    factor = 20
                
                score_sum = player_scores[player]["score"]
                change = Decimal(score_sum) * Decimal(factor) / Decimal(1000)
                change = int(change.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                
                ratings[player] += change
                games_played[player] += player_scores[player]["count"]
            
            # Apply inactivity decay
            else:
                periods_inactive = period_idx - last_played[player]
                if periods_inactive > grace:
                    decay_periods = periods_inactive - grace
                    decay_amount = decay_periods * decay
                    new_rating = min(ratings[player], max(ratings[player] - decay_amount, floor))
                    ratings[player] = new_rating
            
            # Update peak
            if ratings[player] > peaks[player]:
                peaks[player] = ratings[player]
        
        # Assign ratings to players with enough unrated games
        for player in list(unrated_games.keys()):
            if ratings[player] is not None:
                continue
            
            if len(unrated_games[player]) >= min_games:
                avg_rating = sum(unrated_games[player]) // len(unrated_games[player])
                ratings[player] = avg_rating
                peaks[player] = avg_rating
                games_played[player] = len(unrated_games[player])
                unrated_games[player] = []
                last_played[player] = period_idx
    
    # Format output
    result = []
    
    # Players with ratings
    with_rating = [(name, ratings[name], peaks[name], games_played[name]) 
                   for name in ratings if ratings[name] is not None]
    with_rating.sort(key=lambda x: (-x[1], x[3], x[0]))
    
    for name, rating, peak, games in with_rating:
        result.append({"name": name, "rating": rating, "peak": peak, "games": games})
    
    # Players without ratings
    without_rating = [(name, len(unrated_games[name])) 
                      for name in ratings if ratings[name] is None]
    without_rating.sort(key=lambda x: x[0])
    
    for name, games in without_rating:
        result.append({"name": name, "rating": None, "peak": None, "games": games})
    
    return result

def solve(data):
    import math
    from collections import defaultdict
    
    players_input = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_val = data["floor"]
    
    # Player state
    rating = {}  # name -> int or None
    peak = {}    # name -> int or None
    games = {}   # name -> int
    
    for p in players_input:
        name = p["name"]
        rating[name] = p["rating"]
        peak[name] = p["peak"]
        games[name] = p["games"]
    
    all_players = [p["name"] for p in players_input]
    
    # Track inactive periods for decay
    # inactive_streak[name] = number of consecutive periods not played (since having a rating)
    inactive_streak = {name: 0 for name in all_players}
    
    # For players without rating: collected games (list of worths)
    collected = {name: [] for name in all_players}
    
    def round_half_away_from_zero(x):
        if x >= 0:
            return math.floor(x + 0.5)
        else:
            return math.ceil(x - 0.5)
    
    for period_games in periods:
        # Ratings at start of period
        start_rating = dict(rating)
        start_games = dict(games)
        start_peak = dict(peak)
        
        # Determine rated games
        # Forfeit -> not rated
        # Both players have no rating -> not rated
        # pair_limit per pair per period
        
        pair_count = defaultdict(int)  # (a,b) sorted -> count of rated games
        
        rated_games = []
        for game in period_games:
            a, b, winner, forfeit = game["a"], game["b"], game["winner"], game["forfeit"]
            if forfeit:
                continue
            if start_rating[a] is None and start_rating[b] is None:
                continue
            pair_key = tuple(sorted([a, b]))
            if pair_count[pair_key] >= pair_limit:
                continue
            pair_count[pair_key] += 1
            rated_games.append(game)
        
        # Determine who played (for activity tracking)
        played = set()
        for game in period_games:
            a, b, winner, forfeit = game["a"], game["b"], game["winner"], game["forfeit"]
            if forfeit:
                # winner played, loser did not
                played.add(winner)
            else:
                played.add(a)
                played.add(b)
        
        # Process rated games for players WITH rating
        # Accumulate score - expected for each player
        delta_sum = defaultdict(int)  # sum of (score - expected) * 1000 ... actually in points
        score_diff = defaultdict(float)
        
        # Games that count toward games counter
        new_games_vs_rated = defaultdict(int)  # games vs opponent with rating
        
        # For players without rating: collect games
        new_collected = defaultdict(list)
        
        for game in rated_games:
            a, b, winner, forfeit = game["a"], game["b"], game["winner"], game["forfeit"]
            ra, rb = start_rating[a], start_rating[b]
            
            # Score for a
            if winner is None:
                score_a, score_b = 500, 500
            elif winner == a:
                score_a, score_b = 1000, 0
            else:
                score_a, score_b = 0, 1000
            
            if ra is not None and rb is not None:
                # Both have ratings
                diff_a = ra - rb
                diff_a = max(-400, min(400, diff_a))
                expected_a = 500 + diff_a
                diff_b = rb - ra
                diff_b = max(-400, min(400, diff_b))
                expected_b = 500 + diff_b
                
                score_diff[a] += score_a - expected_a
                score_diff[b] += score_b - expected_b
                new_games_vs_rated[a] += 1
                new_games_vs_rated[b] += 1
            elif ra is not None and rb is None:
                # a has rating, b doesn't
                # a: game vs unrated -> doesn't change rating, not added to games
                # b: collect game worth = ra + 400 for win, -400 for loss
                worth = ra + (400 if winner == b else -400 if winner == a else 0)
                new_collected[b].append(worth)
            elif ra is None and rb is not None:
                # b has rating, a doesn't
                worth = rb + (400 if winner == a else -400 if winner == b else 0)
                new_collected[a].append(worth)
        
        # Update collected games for unrated players
        new_ratings = {}  # players who get rating this period
        for name in all_players:
            if rating[name] is None:
                collected[name].extend(new_collected[name])
                if len(collected[name]) >= min_games:
                    # Get rating: average worth rounded down
                    avg = sum(collected[name]) / len(collected[name])
                    new_rat = math.floor(avg)
                    new_ratings[name] = (new_rat, len(collected[name]))
        
        # Update ratings for players with ratings
        for name in all_players:
            if rating[name] is not None and name not in new_ratings:
                # Determine factor
                if start_peak[name] is not None and start_peak[name] >= top:
                    factor = 10
                elif start_games[name] < new_until:
                    factor = 40
                else:
                    factor = 20
                
                sd = score_diff.get(name, 0)
                change = round_half_away_from_zero(sd * factor / 1000)
                rating[name] = rating[name] + change
                games[name] = games[name] + new_games_vs_rated.get(name, 0)
        
        # Apply new ratings
        for name, (new_rat, ng) in new_ratings.items():
            rating[name] = new_rat
            peak[name] = new_rat
            games[name] = ng
            collected[name] = []
        
        # Apply decay for players with rating who didn't play
        for name in all_players:
            if rating[name] is not None and name not in new_ratings:
                if name in played:
                    inactive_streak[name] = 0
                else:
                    inactive_streak[name] += 1
                    if inactive_streak[name] > grace:
                        if rating[name] > floor_val:
                            rating[name] = max(floor_val, rating[name] - decay)
        
        # Update peaks
        for name in all_players:
            if rating[name] is not None and name not in new_ratings:
                if peak[name] is None or rating[name] > peak[name]:
                    peak[name] = rating[name]
    
    # Build output
    rated_players = []
    unrated_players = []
    
    for name in all_players:
        if rating[name] is not None:
            rated_players.append({
                "name": name,
                "rating": rating[name],
                "peak": peak[name],
                "games": games[name]
            })
        else:
            unrated_players.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(collected[name])
            })
    
    rated_players.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated_players.sort(key=lambda x: x["name"])
    
    return rated_players + unrated_players

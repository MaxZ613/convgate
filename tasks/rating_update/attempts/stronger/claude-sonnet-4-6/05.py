def solve(data):
    import math
    from collections import defaultdict
    
    players_data = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top_rating = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_rating = data["floor"]
    
    rating = {}
    peak = {}
    games = {}
    
    for p in players_data:
        name = p["name"]
        rating[name] = p["rating"]
        peak[name] = p["peak"]
        games[name] = p["games"]
    
    all_players = list(rating.keys())
    
    # Collected game values for unrated players
    unrated_collected = defaultdict(list)
    
    # Consecutive inactive periods for each player (only meaningful when rated)
    inactive_count = {name: 0 for name in all_players}
    
    def round_half_away(numerator, denominator=1000):
        """Round numerator/denominator, half away from zero."""
        half = denominator // 2
        if numerator >= 0:
            return (numerator + half) // denominator
        else:
            return -((-numerator + half) // denominator)
    
    for period_games in periods:
        # Snapshot of state at start of period
        start_rating = dict(rating)
        start_peak = dict(peak)
        start_games = dict(games)
        
        # Determine rated games
        pair_count = defaultdict(int)
        is_rated = []
        
        for game in period_games:
            a, b = game["a"], game["b"]
            if game["forfeit"]:
                is_rated.append(False)
                continue
            if start_rating[a] is None and start_rating[b] is None:
                is_rated.append(False)
                continue
            pair_key = tuple(sorted([a, b]))
            if pair_count[pair_key] >= pair_limit:
                is_rated.append(False)
                continue
            pair_count[pair_key] += 1
            is_rated.append(True)
        
        # Who played this period
        played = set()
        for game in period_games:
            a, b, forfeit, winner = game["a"], game["b"], game["forfeit"], game["winner"]
            if forfeit:
                played.add(winner)
            else:
                played.add(a)
                played.add(b)
        
        # Process rated games
        score_sum = defaultdict(int)
        rated_opp_count = defaultdict(int)
        period_unrated = defaultdict(list)
        
        for i, game in enumerate(period_games):
            if not is_rated[i]:
                continue
            a, b, winner = game["a"], game["b"], game["winner"]
            ra, rb = start_rating[a], start_rating[b]
            
            if ra is None:  # a unrated, b rated
                val = rb + (400 if winner == a else -400 if winner == b else 0)
                period_unrated[a].append(val)
            elif rb is None:  # b unrated, a rated
                val = ra + (400 if winner == b else -400 if winner == a else 0)
                period_unrated[b].append(val)
            else:  # both rated
                if winner == a:
                    sa, sb = 1000, 0
                elif winner == b:
                    sa, sb = 0, 1000
                else:
                    sa, sb = 500, 500
                
                diff_a = max(-400, min(400, ra - rb))
                score_sum[a] += sa - (500 + diff_a)
                rated_opp_count[a] += 1
                
                diff_b = max(-400, min(400, rb - ra))
                score_sum[b] += sb - (500 + diff_b)
                rated_opp_count[b] += 1
        
        # Accumulate unrated collections
        for name, vals in period_unrated.items():
            unrated_collected[name].extend(vals)
        
        # Compute new state
        new_ratings = dict(start_rating)
        new_games = dict(start_games)
        
        # Update rated players with rated opponents
        for name in all_players:
            if start_rating[name] is not None and name in score_sum:
                if start_peak[name] is not None and start_peak[name] >= top_rating:
                    factor = 10
                elif start_games[name] < new_until:
                    factor = 40
                else:
                    factor = 20
                change = round_half_away(score_sum[name] * factor)
                new_ratings[name] = start_rating[name] + change
                new_games[name] = start_games[name] + rated_opp_count[name]
        
        # Check unrated players for first rating
        for name in all_players:
            if start_rating[name] is None and len(unrated_collected[name]) >= min_games:
                collected = unrated_collected[name]
                new_r = math.floor(sum(collected) / len(collected))
                new_ratings[name] = new_r
                new_games[name] = len(collected)
                del unrated_collected[name]
                inactive_count[name] = 0  # fresh start for decay tracking
        
        # Apply decay for rated players who didn't play
        for name in all_players:
            if start_rating[name] is not None:
                if name not in played:
                    inactive_count[name] += 1
                    if inactive_count[name] > grace:
                        r = new_ratings[name]
                        if r > floor_rating:
                            new_ratings[name] = max(floor_rating, r - decay)
                else:
                    inactive_count[name] = 0
        
        # Update peaks
        new_peak = dict(peak)
        for name in all_players:
            r = new_ratings[name]
            if r is not None:
                if new_peak[name] is None:
                    new_peak[name] = r
                elif r > new_peak[name]:
                    new_peak[name] = r
        
        rating = new_ratings
        games = new_games
        peak = new_peak
    
    # Build output
    rated_out = []
    unrated_out = []
    
    for name in all_players:
        if rating[name] is not None:
            rated_out.append({
                "name": name,
                "rating": rating[name],
                "peak": peak[name],
                "games": games[name]
            })
        else:
            rated_out_games = len(unrated_collected.get(name, []))
            unrated_out.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": rated_out_games
            })
    
    rated_out.sort(key=lambda p: (-p["rating"], p["games"], p["name"]))
    unrated_out.sort(key=lambda p: p["name"])
    
    return rated_out + unrated_out

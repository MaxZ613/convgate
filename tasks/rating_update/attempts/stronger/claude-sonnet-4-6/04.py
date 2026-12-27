def solve(data):
    import math
    
    players_input = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_val = data["floor"]
    
    state = {}
    for p in players_input:
        state[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": [],
            "no_play_streak": 0,
        }
    
    def round_half_away(x):
        if x >= 0:
            return math.floor(x + 0.5)
        else:
            return math.ceil(x - 0.5)
    
    for period_games in periods:
        start_rating = {name: state[name]["rating"] for name in state}
        start_games = {name: state[name]["games"] for name in state}
        start_peak = {name: state[name]["peak"] for name in state}
        
        # Determine rated games
        pair_count = {}
        rated_game_list = []
        
        for game in period_games:
            a, b = game["a"], game["b"]
            forfeit = game["forfeit"]
            
            if forfeit:
                continue
            
            if start_rating[a] is None and start_rating[b] is None:
                continue
            
            key = (min(a, b), max(a, b))
            count = pair_count.get(key, 0)
            if count >= pair_limit:
                continue
            
            pair_count[key] = count + 1
            rated_game_list.append(game)
        
        # Participation
        participated = set()
        for game in period_games:
            a, b = game["a"], game["b"]
            forfeit = game["forfeit"]
            winner = game["winner"]
            if forfeit:
                participated.add(winner)
            else:
                participated.add(a)
                participated.add(b)
        
        # Accumulate score differences and game counts
        score_sum = {name: 0 for name in state}
        games_added = {name: 0 for name in state}
        
        for game in rated_game_list:
            a, b = game["a"], game["b"]
            winner = game["winner"]
            ra = start_rating[a]
            rb = start_rating[b]
            
            if winner == a:
                score_a, score_b = 1000, 0
            elif winner == b:
                score_a, score_b = 0, 1000
            else:
                score_a, score_b = 500, 500
            
            if ra is not None and rb is not None:
                diff_a = min(400, max(-400, ra - rb))
                exp_a = 500 + diff_a
                diff_b = min(400, max(-400, rb - ra))
                exp_b = 500 + diff_b
                
                score_sum[a] += score_a - exp_a
                score_sum[b] += score_b - exp_b
                games_added[a] += 1
                games_added[b] += 1
            elif ra is not None:
                # b is unrated
                worth = ra + (400 if winner == b else (-400 if winner == a else 0))
                state[b]["collected"].append(worth)
            else:
                # a is unrated
                worth = rb + (400 if winner == a else (-400 if winner == b else 0))
                state[a]["collected"].append(worth)
        
        # Update rated players
        for name in state:
            if start_rating[name] is not None:
                sg = start_games[name]
                sp = start_peak[name]
                
                if sp >= top:
                    factor = 10
                elif sg < new_until:
                    factor = 40
                else:
                    factor = 20
                
                change = round_half_away(score_sum[name] * factor / 1000)
                new_r = start_rating[name] + change
                state[name]["rating"] = new_r
                state[name]["games"] = sg + games_added[name]
                
                if new_r > sp:
                    state[name]["peak"] = new_r
        
        # Check unrated -> rated transition
        newly_rated = set()
        for name in state:
            if start_rating[name] is None:
                collected = state[name]["collected"]
                if len(collected) >= min_games:
                    avg = sum(collected) / len(collected)
                    new_rating = math.floor(avg)
                    state[name]["rating"] = new_rating
                    state[name]["peak"] = new_rating
                    state[name]["games"] = len(collected)
                    state[name]["collected"] = []
                    newly_rated.add(name)
        
        # Decay and streak update
        for name in state:
            if start_rating[name] is not None:
                if name not in participated:
                    state[name]["no_play_streak"] += 1
                    if state[name]["no_play_streak"] > grace:
                        r = state[name]["rating"]
                        if r > floor_val:
                            state[name]["rating"] = max(floor_val, r - decay)
                else:
                    state[name]["no_play_streak"] = 0
            elif name in newly_rated:
                # Just got a rating, streak starts fresh
                state[name]["no_play_streak"] = 0
    
    # Build output
    rated_players = []
    unrated_players = []
    
    for name in state:
        s = state[name]
        if s["rating"] is not None:
            rated_players.append({
                "name": name,
                "rating": s["rating"],
                "peak": s["peak"],
                "games": s["games"]
            })
        else:
            unrated_players.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(s["collected"])
            })
    
    rated_players.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated_players.sort(key=lambda x: x["name"])
    
    return rated_players + unrated_players

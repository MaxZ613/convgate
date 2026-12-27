def solve(data):
    import math
    
    players_data = data["players"]
    periods = data["periods"]
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top_rating = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor_val = data["floor"]
    
    def round_half_away_from_zero(x):
        if x >= 0:
            return math.floor(x + 0.5)
        else:
            return math.ceil(x - 0.5)
    
    state = {}
    for p in players_data:
        state[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": [],
            "inactive": 0,
        }
    
    for period_games in periods:
        start_rating = {name: state[name]["rating"] for name in state}
        start_games = {name: state[name]["games"] for name in state}
        start_peak = {name: state[name]["peak"] for name in state}
        start_inactive = {name: state[name]["inactive"] for name in state}
        
        pair_count = {}
        rated_flags = []
        
        for game in period_games:
            a, b = game["a"], game["b"]
            if game["forfeit"]:
                rated_flags.append(False)
                continue
            if start_rating[a] is None and start_rating[b] is None:
                rated_flags.append(False)
                continue
            key = (min(a, b), max(a, b))
            cnt = pair_count.get(key, 0)
            if cnt >= pair_limit:
                rated_flags.append(False)
            else:
                pair_count[key] = cnt + 1
                rated_flags.append(True)
        
        played = set()
        for game in period_games:
            a, b = game["a"], game["b"]
            if game["forfeit"]:
                played.add(game["winner"])
            else:
                played.add(a)
                played.add(b)
        
        score_sum = {name: 0 for name in state}
        games_vs_rated = {name: 0 for name in state}
        new_collected = {name: [] for name in state}
        
        for i, game in enumerate(period_games):
            if not rated_flags[i]:
                continue
            a, b = game["a"], game["b"]
            winner = game["winner"]
            ra = start_rating[a]
            rb = start_rating[b]
            
            if winner is None:
                score_a, score_b = 500, 500
            elif winner == a:
                score_a, score_b = 1000, 0
            else:
                score_a, score_b = 0, 1000
            
            if ra is not None and rb is not None:
                diff_a = max(-400, min(400, ra - rb))
                exp_a = 500 + diff_a
                diff_b = max(-400, min(400, rb - ra))
                exp_b = 500 + diff_b
                score_sum[a] += score_a - exp_a
                score_sum[b] += score_b - exp_b
                games_vs_rated[a] += 1
                games_vs_rated[b] += 1
            elif ra is not None:
                worth = ra + (400 if winner == b else -400 if winner == a else 0)
                new_collected[b].append(worth)
            else:
                worth = rb + (400 if winner == a else -400 if winner == b else 0)
                new_collected[a].append(worth)
        
        new_state = {}
        for name in state:
            s = state[name]
            r = s["rating"]
            pk = s["peak"]
            g = s["games"]
            coll = s["collected"] + new_collected[name]
            
            if name in played:
                new_inactive = 0
            else:
                new_inactive = start_inactive[name] + 1
            
            if r is not None:
                if start_peak[name] >= top_rating:
                    factor = 10
                elif start_games[name] < new_until:
                    factor = 40
                else:
                    factor = 20
                
                delta = score_sum[name]
                change = round_half_away_from_zero(delta * factor / 1000)
                new_r = r + change
                new_g = g + games_vs_rated[name]
                
                if name not in played and new_inactive > grace:
                    if r > floor_val:
                        new_r = max(floor_val, new_r - decay)
                
                new_pk = max(pk, new_r)
                
                new_state[name] = {
                    "rating": new_r,
                    "peak": new_pk,
                    "games": new_g,
                    "collected": coll,
                    "inactive": new_inactive,
                }
            else:
                if len(coll) >= min_games:
                    new_r = math.floor(sum(coll) / len(coll))
                    new_g = len(coll)
                    new_state[name] = {
                        "rating": new_r,
                        "peak": new_r,
                        "games": new_g,
                        "collected": coll,
                        "inactive": 0,
                    }
                else:
                    new_state[name] = {
                        "rating": None,
                        "peak": None,
                        "games": g,
                        "collected": coll,
                        "inactive": new_inactive,
                    }
        
        state = new_state
    
    rated = []
    unrated = []
    
    for name, s in state.items():
        if s["rating"] is not None:
            rated.append({
                "name": name,
                "rating": s["rating"],
                "peak": s["peak"],
                "games": s["games"]
            })
        else:
            unrated.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(s["collected"])
            })
    
    rated.sort(key=lambda x: (-x["rating"], x["games"], x["name"]))
    unrated.sort(key=lambda x: x["name"])
    
    return rated + unrated

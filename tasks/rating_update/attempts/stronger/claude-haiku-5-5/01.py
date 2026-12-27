from collections import defaultdict


def _round_half_away(x_num, den):
    # round x_num/den to nearest integer, half away from zero; den > 0
    if x_num >= 0:
        return (2 * x_num + den) // (2 * den)
    return -((2 * (-x_num) + den) // (2 * den))


def solve(data):
    min_games = data["min_games"]
    pair_limit = data["pair_limit"]
    new_until = data["new_until"]
    top = data["top"]
    grace = data["grace"]
    decay = data["decay"]
    floor = data["floor"]

    players = {}
    for p in data["players"]:
        players[p["name"]] = {
            "rating": p["rating"],
            "peak": p["peak"],
            "games": p["games"],
            "collected": [],  # worth values for unrated players
            "idle": 0,        # consecutive idle periods (for rated players)
        }

    for period in data["periods"]:
        # snapshot ratings at period start
        start = {name: st["rating"] for name, st in players.items()}
        start_games = {name: st["games"] for name, st in players.items()}
        start_peak = {name: st["peak"] for name, st in players.items()}

        # participation
        active = set()
        for g in period:
            a, b = g["a"], g["b"]
            if g["forfeit"]:
                # winner counts as played; loser does not
                if g["winner"] is not None:
                    active.add(g["winner"])
            else:
                active.add(a)
                active.add(b)

        # rated games, with pair limit
        pair_count = defaultdict(int)
        rated = []  # (a, b, score_a) where score_a in {1000,500,0}
        for g in period:
            if g["forfeit"]:
                continue
            a, b = g["a"], g["b"]
            ra, rb = start[a], start[b]
            if ra is None and rb is None:
                continue
            key = (a, b) if a < b else (b, a)
            pair_count[key] += 1
            if pair_count[key] > pair_limit:
                continue
            w = g["winner"]
            if w is None:
                sa = 500
            elif w == a:
                sa = 1000
            else:
                sa = 0
            rated.append((a, b, sa))

        # accumulate rating changes for rated players
        delta_num = defaultdict(int)  # sum of (score - expected)
        game_add = defaultdict(int)
        collect = defaultdict(list)

        for a, b, sa in rated:
            ra, rb = start[a], start[b]
            if ra is not None and rb is not None:
                diff_a = ra - rb
                if diff_a > 400:
                    diff_a = 400
                elif diff_a < -400:
                    diff_a = -400
                exp_a = 500 + diff_a
                delta_num[a] += sa - exp_a
                delta_num[b] += (1000 - sa) - (1000 - exp_a)
                game_add[a] += 1
                game_add[b] += 1
            elif ra is None and rb is not None:
                # a unrated, b rated
                worth = rb + (400 if sa == 1000 else (-400 if sa == 0 else 0))
                if sa == 500:
                    worth = rb
                collect[a].append(worth)
            elif rb is None and ra is not None:
                worth = ra + (400 if sa == 0 else (-400 if sa == 1000 else 0))
                if sa == 500:
                    worth = ra
                collect[b].append(worth)

        # apply rating changes for rated players
        for name, st in players.items():
            r0 = start[name]
            if r0 is None:
                continue
            if delta_num.get(name, 0) != 0 or game_add.get(name, 0) > 0:
                if start_peak[name] is not None and start_peak[name] >= top:
                    factor = 10
                elif start_games[name] < new_until:
                    factor = 40
                else:
                    factor = 20
                num = delta_num.get(name, 0) * factor
                change = _round_half_away(num, 1000)
                st["rating"] = r0 + change
                st["games"] += game_add.get(name, 0)
                if st["peak"] is None or st["rating"] > st["peak"]:
                    st["peak"] = st["rating"]

        # decay for idle rated players
        for name, st in players.items():
            if start[name] is None:
                continue
            if name in active:
                st["idle"] = 0
                continue
            st["idle"] += 1
            if st["idle"] > grace and st["rating"] is not None and st["rating"] > floor:
                st["rating"] = max(floor, st["rating"] - decay)

        # collect for unrated players and assign ratings
        for name, st in players.items():
            if start[name] is not None:
                continue
            if name in collect:
                st["collected"].extend(collect[name])
            if st["rating"] is None:
                st["games"] = len(st["collected"])
                if len(st["collected"]) >= min_games and st["collected"]:
                    total = sum(st["collected"])
                    cnt = len(st["collected"])
                    st["rating"] = total // cnt
                    st["peak"] = st["rating"]
                    st["games"] = cnt
                    st["idle"] = 0

    rated_list = []
    unrated_list = []
    for name, st in players.items():
        if st["rating"] is not None:
            rated_list.append({
                "name": name,
                "rating": st["rating"],
                "peak": st["peak"],
                "games": st["games"],
            })
        else:
            unrated_list.append({
                "name": name,
                "rating": None,
                "peak": None,
                "games": len(st["collected"]),
            })

    rated_list.sort(key=lambda d: (-d["rating"], d["games"], d["name"]))
    unrated_list.sort(key=lambda d: d["name"])
    return rated_list + unrated_list

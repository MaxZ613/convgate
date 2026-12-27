from datetime import date


def solve(data):
    events = data.get("events", [])
    points = data.get("points", [])
    best = data.get("best", 0)
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data.get("min_starts", 0)

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Group events and compute per-result points.
    # Each player's results: list of dict(day, place, pts, dq, first)
    players = {}

    for ev in events:
        day_str = ev["day"]
        day = date.fromisoformat(day_str)
        results = ev.get("results", [])
        # Group by place among non-disqualified players
        place_groups = {}
        for r in results:
            if r["place"] is not None:
                place_groups.setdefault(r["place"], []).append(r)
        # Compute shared points for each place group
        share = {}
        for place, group in place_groups.items():
            n = len(group)
            # places occupied: place, place+1, ..., place+n-1
            total = sum(base_points(place + k) for k in range(n))
            each = total // n
            for r in group:
                share[id(r)] = each
        half = day <= half_until
        for r in results:
            name = r["player"]
            dq = r["place"] is None
            if dq:
                pts = 0
            else:
                pts = share[id(r)]
            if half:
                pts = (pts + 1) // 2
            first = (not dq) and r["place"] == 1
            players.setdefault(name, []).append({
                "day": day,
                "day_str": day_str,
                "pts": pts,
                "dq": dq,
                "first": first,
            })

    table = []
    for name, res in players.items():
        starts = len(res)
        total_all = sum(x["pts"] for x in res)
        dqs = [x for x in res if x["dq"]]
        others = [x for x in res if not x["dq"]]

        if starts <= best:
            counting = list(res)
            dropped = []
        else:
            # disqualifications always count; they use up slots
            slots = best - len(dqs)
            if slots < 0:
                # more disqualifications than best: all dq count (never dropped)
                counting = list(dqs)
                dropped = others[:]
            else:
                ordered = sorted(others, key=lambda x: (-x["pts"], -x["day"].toordinal()))
                kept = ordered[:slots]
                dropped = ordered[slots:]
                counting = dqs + kept
        season_pts = sum(x["pts"] for x in counting)
        firsts = sum(1 for x in counting if x["first"])
        dropped_days = sorted(x["day_str"] for x in dropped)
        table.append({
            "player": name,
            "points": season_pts,
            "starts": starts,
            "firsts": firsts,
            "all": total_all,
            "dropped": dropped_days,
            "ranked": starts >= min_starts,
        })

    ranked = [t for t in table if t["ranked"]]
    unranked = [t for t in table if not t["ranked"]]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["all"], t["player"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["all"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key = key
        prev_rank = rank
        out.append({
            "rank": rank,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    unranked.sort(key=lambda t: t["player"])
    for t in unranked:
        out.append({
            "rank": None,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    return out

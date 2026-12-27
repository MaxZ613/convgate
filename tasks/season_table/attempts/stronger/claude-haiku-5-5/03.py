from datetime import date


def solve(data):
    events = data.get("events", []) or []
    points = data.get("points", []) or []
    best = data["best"]
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data["min_starts"]

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Collect per-player results
    # each result: dict(day, points, place, dq, first)
    players = {}

    for ev in events:
        day_s = ev["day"]
        day = date.fromisoformat(day_s)
        results = ev.get("results", []) or []
        # group by place for ties (non-null places only)
        groups = {}
        for r in results:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r)
        # compute shared points per result
        pts_for = {}
        for place, grp in groups.items():
            n = len(grp)
            total = sum(base_points(place + k) for k in range(n))
            share = total // n
            for r in grp:
                pts_for[id(r)] = share
        for r in results:
            if r["place"] is None:
                p = 0
            else:
                p = pts_for[id(r)]
            if day <= half_until:
                p = -(-p // 2)  # ceil(p/2)
            players.setdefault(r["player"], []).append({
                "day": day,
                "day_s": day_s,
                "points": p,
                "place": r["place"],
                "dq": r["place"] is None,
                "first": r["place"] == 1,
            })

    table = []
    for name, res in players.items():
        starts = len(res)
        dqs = [x for x in res if x["dq"]]
        nondq = [x for x in res if not x["dq"]]
        # sort non-dq: most points first, then later day first
        nondq_sorted = sorted(nondq, key=lambda x: (-x["points"], -x["day"].toordinal()))
        remaining = max(best - len(dqs), 0)
        if starts <= best:
            # all count; but dqs always count (they are never dropped)
            counted_nondq = nondq_sorted
            dropped_nondq = []
        else:
            counted_nondq = nondq_sorted[:remaining]
            dropped_nondq = nondq_sorted[remaining:]
        counted = dqs + counted_nondq
        # Note: if starts <= best, all counted; dqs counted anyway.
        season_points = sum(x["points"] for x in counted)
        firsts = sum(1 for x in counted if x["first"])
        total_all = sum(x["points"] for x in res)
        dropped_days = sorted(x["day_s"] for x in dropped_nondq)
        table.append({
            "player": name,
            "points": season_points,
            "starts": starts,
            "firsts": firsts,
            "total_all": total_all,
            "dropped": dropped_days,
            "ranked": starts >= min_starts,
        })

    ranked = [t for t in table if t["ranked"]]
    unranked = [t for t in table if not t["ranked"]]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"], t["player"]))

    out = []
    prev_key = None
    rank = 0
    for idx, t in enumerate(ranked, start=1):
        key = (t["points"], t["firsts"], t["total_all"])
        if key != prev_key:
            rank = idx
            prev_key = key
        out.append({
            "rank": rank,
            "player": t["player"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })

    for t in sorted(unranked, key=lambda t: t["player"]):
        out.append({
            "rank": None,
            "player": t["player"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })

    return out

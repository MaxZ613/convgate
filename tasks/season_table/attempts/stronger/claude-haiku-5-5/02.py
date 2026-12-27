from datetime import date


def solve(data):
    events = data.get("events", []) or []
    points = data.get("points", []) or []
    best = int(data.get("best", 0))
    half_until = date.fromisoformat(data["half_until"])
    min_starts = int(data.get("min_starts", 0))

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Per player: list of records
    # record: dict(day, pts, dq, first)
    players = {}

    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", []) or []
        # group by place for tie sharing (only non-null places)
        place_groups = {}
        for r in results:
            if r.get("place") is not None:
                place_groups.setdefault(r["place"], []).append(r)
        # compute per-player points for this event
        event_pts = {}
        for place, group in place_groups.items():
            n = len(group)
            total = sum(base_points(place + k) for k in range(n))
            share = total // n
            for r in group:
                event_pts[r["player"]] = share
        for r in results:
            name = r["player"]
            dq = r.get("place") is None
            if dq:
                pts = 0
            else:
                pts = event_pts.get(name, 0)
            if day <= half_until:
                pts = (pts + 1) // 2
            first = (not dq) and r.get("place") == 1
            players.setdefault(name, []).append(
                {"day": day, "pts": pts, "dq": dq, "first": first}
            )

    table = []
    for name, recs in players.items():
        starts = len(recs)
        dqs = [x for x in recs if x["dq"]]
        others = [x for x in recs if not x["dq"]]
        # disqualifications always count; they use up slots
        remaining = max(best - len(dqs), 0)
        # sort others by points desc, later day first on ties
        others_sorted = sorted(others, key=lambda x: (-x["pts"], -x["day"].toordinal()))
        counted_others = others_sorted[:remaining]
        dropped_others = others_sorted[remaining:]
        counted = dqs + counted_others
        # if dqs exceed best, all dqs still counted; others none
        if len(dqs) > best:
            counted_others = []
            dropped_others = others_sorted
            counted = dqs
        season_pts = sum(x["pts"] for x in counted)
        firsts = sum(1 for x in counted if x["first"])
        total_all = sum(x["pts"] for x in recs)
        dropped_days = sorted(x["day"] for x in dropped_others)
        table.append({
            "player": name,
            "points": season_pts,
            "firsts": firsts,
            "total_all": total_all,
            "starts": starts,
            "dropped": [d.isoformat() for d in dropped_days],
        })

    ranked = [t for t in table if t["starts"] >= min_starts]
    unranked = [t for t in table if t["starts"] < min_starts]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"], t["player"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total_all"])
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

    for t in sorted(unranked, key=lambda t: t["player"]):
        out.append({
            "rank": None,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    return out

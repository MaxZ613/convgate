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
    # each result: dict(day, pts, place, dq)
    players = {}
    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", []) or []
        # group by place for tie sharing
        valid = [r for r in results if r.get("place") is not None]
        groups = {}
        for r in valid:
            groups.setdefault(r["place"], []).append(r)
        # compute shared points per player
        share = {}
        for place, members in groups.items():
            total = 0
            for k in range(len(members)):
                total += base_points(place + k)
            n = len(members)
            each = total // n
            for m in members:
                share[m["player"]] = each
        for r in results:
            name = r["player"]
            dq = r.get("place") is None
            if dq:
                pts = 0
            else:
                pts = share.get(name, 0)
            if day <= half_until:
                pts = (pts + 1) // 2
            first = (not dq) and r["place"] == 1
            players.setdefault(name, []).append(
                {"day": day, "pts": pts, "place": r.get("place"), "dq": dq, "first": first}
            )

    table = []
    for name, res in players.items():
        starts = len(res)
        dqs = [x for x in res if x["dq"]]
        others = [x for x in res if not x["dq"]]
        # keep disqualifications (never dropped), up to best
        # per spec: disqualifications always kept; they use up slots
        kept_dq = dqs
        slots = best - len(kept_dq)
        if slots < 0:
            slots = 0
        # sort others by points desc, then later day first
        others_sorted = sorted(others, key=lambda x: (-x["pts"], -x["day"].toordinal()))
        kept_others = others_sorted[:slots]
        dropped_others = others_sorted[slots:]
        counted = kept_dq + kept_others
        season_points = sum(x["pts"] for x in counted)
        firsts = sum(1 for x in counted if x["first"])
        total_all = sum(x["pts"] for x in res)
        dropped_days = sorted(x["day"] for x in dropped_others)
        table.append({
            "player": name,
            "points": season_points,
            "firsts": firsts,
            "total_all": total_all,
            "starts": starts,
            "dropped": [d.isoformat() for d in dropped_days],
            "ranked": starts >= min_starts,
        })

    ranked = [t for t in table if t["ranked"]]
    unranked = [t for t in table if not t["ranked"]]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"], t["player"]))
    out = []
    prev_key = None
    rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total_all"])
        if key != prev_key:
            rank = i + 1
            prev_key = key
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

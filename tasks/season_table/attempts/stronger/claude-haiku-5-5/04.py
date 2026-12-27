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

    # Gather results per player
    # each entry: dict(day, pts, place, dq)
    players = {}

    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", [])
        # group by place for ties (non-disqualified only)
        groups = {}
        for r in results:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r)
        # compute shared points per result
        shared = {}
        for place, members in groups.items():
            k = len(members)
            total = sum(base_points(place + i) for i in range(k))
            share = total // k
            for m in members:
                shared[m["player"]] = share
        for r in results:
            name = r["player"]
            dq = r["place"] is None
            if dq:
                pts = 0
            else:
                pts = shared[name]
            if day <= half_until:
                pts = -(-pts // 2)  # ceil(pts/2)
            players.setdefault(name, []).append({
                "day": day,
                "pts": pts,
                "place": r["place"],
                "dq": dq,
            })

    rows = []
    for name, res in players.items():
        starts = len(res)
        total_all = sum(x["pts"] for x in res)
        dq_list = [x for x in res if x["dq"]]
        non_dq = [x for x in res if not x["dq"]]

        # Disqualifications are always kept; they use up slots.
        slots_left = max(best - len(dq_list), 0)
        # Sort other results: most points first, later day first on ties.
        non_dq_sorted = sorted(non_dq, key=lambda x: (-x["pts"], -x["day"].toordinal()))
        kept_nondq = non_dq_sorted[:slots_left]
        dropped_nondq = non_dq_sorted[slots_left:]

        kept = dq_list + kept_nondq
        if len(res) <= best:
            # Everything counts when there are at most `best` results.
            kept = list(res)
            dropped_nondq = []
        season_points = sum(x["pts"] for x in kept)
        dropped_days = sorted(x["day"] for x in dropped_nondq)

        firsts = sum(1 for x in kept if (not x["dq"]) and x["place"] == 1)
        rows.append({
            "player": name,
            "points": season_points,
            "firsts": firsts,
            "total_all": total_all,
            "starts": starts,
            "dropped": [d.isoformat() for d in dropped_days],
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]

    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total_all"], r["player"]))

    out = []
    prev_key = None
    current_rank = 0
    for idx, r in enumerate(ranked, start=1):
        key = (r["points"], r["firsts"], r["total_all"])
        if key != prev_key:
            current_rank = idx
            prev_key = key
        out.append({
            "rank": current_rank,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })

    for r in sorted(unranked, key=lambda r: r["player"]):
        out.append({
            "rank": None,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })

    return out

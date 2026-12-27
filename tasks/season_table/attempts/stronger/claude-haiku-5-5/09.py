from datetime import date


def solve(data):
    events = data.get("events", []) or []
    points = data.get("points", []) or []
    best = data.get("best", 0)
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data.get("min_starts", 0)

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Group results by event for tie splitting.
    players = {}  # name -> list of entries
    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", []) or []
        # group by place among non-null
        groups = {}
        for r in results:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r["player"])
        # compute each player's raw points for this event
        raw = {}
        for place, names in groups.items():
            n = len(names)
            # sum of points for places occupied by this group: place .. place+n-1
            total = sum(base_points(place + k) for k in range(n))
            share = total // n
            for nm in names:
                raw[nm] = share
        for r in results:
            nm = r["player"]
            disq = r["place"] is None
            p = 0 if disq else raw.get(nm, 0)
            if day <= half_until:
                p = (p + 1) // 2
            players.setdefault(nm, []).append({
                "day": day,
                "points": p,
                "place": r["place"],
                "disq": disq,
            })

    out_ranked = []
    out_unranked = []
    for nm, entries in players.items():
        starts = len(entries)
        disqs = [e for e in entries if e["disq"]]
        others = [e for e in entries if not e["disq"]]
        # disqualifications always count (never dropped), use up slots
        if len(disqs) >= best:
            # all disqualifications are kept regardless; no others counted
            counted = list(disqs)
            kept_disq = disqs
        else:
            counted = list(disqs)
        remaining = best - len(disqs)
        if len(disqs) <= best or True:
            # sort other results: points desc, later day first
            srt = sorted(others, key=lambda e: (-e["points"], -e["day"].toordinal()))
            if remaining > 0:
                kept_others = srt[:remaining]
                dropped_others = srt[remaining:]
            else:
                kept_others = []
                dropped_others = srt
            counted = disqs + kept_others
        dropped = sorted(e["day"] for e in dropped_others) if False else None
        # compute dropped list
        if len(disqs) >= best and best >= 0:
            dropped_list = sorted([e["day"] for e in others])
        else:
            dropped_list = sorted([e["day"] for e in dropped_others])
        season_points = sum(e["points"] for e in counted)
        firsts = sum(1 for e in counted if e["place"] == 1)
        total_all = sum(e["points"] for e in entries)
        rec = {
            "player": nm,
            "points": season_points,
            "starts": starts,
            "dropped": [d.isoformat() for d in dropped_list],
            "_firsts": firsts,
            "_total": total_all,
        }
        if starts >= min_starts:
            out_ranked.append(rec)
        else:
            out_unranked.append(rec)

    out_ranked.sort(key=lambda r: (-r["points"], -r["_firsts"], -r["_total"], r["player"]))
    result = []
    prev_key = None
    rank = 0
    for i, r in enumerate(out_ranked):
        key = (r["points"], r["_firsts"], r["_total"])
        if key != prev_key:
            rank = i + 1
            prev_key = key
        result.append({
            "rank": rank,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })
    out_unranked.sort(key=lambda r: r["player"])
    for r in out_unranked:
        result.append({
            "rank": None,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })
    return result

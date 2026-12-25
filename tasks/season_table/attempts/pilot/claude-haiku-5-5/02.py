from datetime import date


def solve(data):
    events = data.get("events", [])
    points = data.get("points", [])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    def pts_at(i):
        # i is a 1-based place
        if 1 <= i <= len(points):
            return points[i - 1]
        return 0

    recs = {}  # player -> list of records
    for ev in events:
        day = ev["day"]
        results = ev["results"]
        groups = {}
        for r in results:
            p = r["place"]
            if p is not None:
                groups.setdefault(p, []).append(r)
        award = {}
        for p, lst in groups.items():
            k = len(lst)
            s = sum(pts_at(i) for i in range(p, p + k))
            award[p] = s // k
        half = day <= half_until
        for r in results:
            p = r["place"]
            if p is None:
                pts = 0
                dq = True
            else:
                pts = award[p]
                dq = False
            if half:
                pts = (pts + 1) // 2
            recs.setdefault(r["player"], []).append({
                "day": day,
                "ord": date.fromisoformat(day).toordinal(),
                "pts": pts,
                "dq": dq,
                "place": p,
            })

    table = []
    for name, items in recs.items():
        dq_count = sum(1 for x in items if x["dq"])
        r_slots = max(0, best - dq_count)
        nondq = [x for x in items if not x["dq"]]
        nondq.sort(key=lambda x: (-x["pts"], -x["ord"]))
        counted = nondq[:r_slots]
        dropped = nondq[r_slots:]
        season = sum(x["pts"] for x in counted)
        firsts = sum(1 for x in counted if x["place"] == 1)
        total = sum(x["pts"] for x in items)
        starts = len(items)
        table.append({
            "player": name,
            "points": season,
            "firsts": firsts,
            "total": total,
            "starts": starts,
            "dropped": sorted(x["day"] for x in dropped),
        })

    ranked = [t for t in table if t["starts"] >= min_starts]
    unranked = [t for t in table if t["starts"] < min_starts]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total"], t["player"]))
    out = []
    prev_key = None
    rank = 0
    for idx, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total"])
        if key != prev_key:
            rank = idx + 1
            prev_key = key
        out.append({
            "rank": rank,
            "player": t["player"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })

    unranked.sort(key=lambda t: t["player"])
    for t in unranked:
        out.append({
            "rank": None,
            "player": t["player"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })
    return out

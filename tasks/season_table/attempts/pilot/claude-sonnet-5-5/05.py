def solve(data):
    events = data.get("events", [])
    pts = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    def pp(place):
        return pts[place - 1] if 1 <= place <= len(pts) else 0

    players = {}  # name -> list of (day, points, place, dq)
    for ev in events:
        day = ev["day"]
        res = ev["results"]
        cnt = {}
        for r in res:
            if r["place"] is not None:
                cnt[r["place"]] = cnt.get(r["place"], 0) + 1
        for r in res:
            pl = r["place"]
            if pl is None:
                p = 0
                dq = True
            else:
                dq = False
                k = cnt[pl]
                p = sum(pp(x) for x in range(pl, pl + k)) // k
                if day <= half_until:
                    p = (p + 1) // 2
            players.setdefault(r["player"], []).append((day, p, pl, dq))

    rows = []
    for name, rs in players.items():
        dqs = [r for r in rs if r[3]]
        others = [r for r in rs if not r[3]]
        slots = max(0, best - len(dqs))
        others_sorted = sorted(others, key=lambda r: (-r[1], _neg(r[0])))
        counted = others_sorted[:slots]
        dropped = others_sorted[slots:]
        points = sum(r[1] for r in counted)
        firsts = sum(1 for r in counted if r[2] == 1)
        total = sum(r[1] for r in rs)
        rows.append({
            "player": name,
            "points": points,
            "starts": len(rs),
            "dropped": sorted(r[0] for r in dropped),
            "key": (-points, -firsts, -total),
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]
    ranked.sort(key=lambda r: (r["key"], r["player"]))
    out = []
    prev = None
    rank = 0
    for i, r in enumerate(ranked):
        if r["key"] != prev:
            rank = i + 1
            prev = r["key"]
        out.append({"rank": rank, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    unranked.sort(key=lambda r: r["player"])
    for r in unranked:
        out.append({"rank": None, "player": r["player"], "points": r["points"],
                    "starts": r["starts"], "dropped": r["dropped"]})
    return out


def _neg(day):
    # later day first: sort by negated date ordinal
    y, m, d = day.split("-")
    return -(int(y) * 10000 + int(m) * 100 + int(d))

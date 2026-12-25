from collections import Counter, defaultdict


def solve(data):
    events = data.get("events", [])
    points = data.get("points", [])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    npts = len(points)

    # player -> list of entries: dict(day, pts, dq, place)
    entries = defaultdict(list)

    for ev in events:
        day = ev["day"]
        results = ev.get("results", [])
        cnt = Counter(r["place"] for r in results if r["place"] is not None)
        for r in results:
            p = r["place"]
            name = r["player"]
            if p is None:
                pts = 0
                dq = True
            else:
                dq = False
                k = cnt[p]
                s = 0
                for i in range(p - 1, p - 1 + k):
                    if 0 <= i < npts:
                        s += points[i]
                pts = s // k
            if day <= half_until:
                pts = (pts + 1) // 2
            entries[name].append({"day": day, "pts": pts, "dq": dq, "place": p})

    info = []
    for name in entries:
        ents = entries[name]
        dqs = [e for e in ents if e["dq"]]
        others = [e for e in ents if not e["dq"]]
        others.sort(key=lambda e: (-e["pts"], -_dayord(e["day"])))
        slots = max(0, best - len(dqs))
        counted = others[:slots]
        dropped = others[slots:]
        season = sum(e["pts"] for e in counted)
        firsts = sum(1 for e in counted if e["place"] == 1)
        total = sum(e["pts"] for e in ents)
        starts = len(ents)
        info.append({
            "player": name,
            "points": season,
            "firsts": firsts,
            "total": total,
            "starts": starts,
            "dropped": sorted(e["day"] for e in dropped),
            "ranked": starts >= min_starts,
        })

    ranked = [x for x in info if x["ranked"]]
    unranked = [x for x in info if not x["ranked"]]

    ranked.sort(key=lambda x: (-x["points"], -x["firsts"], -x["total"]))
    prev_key = None
    prev_rank = 0
    for idx, x in enumerate(ranked):
        key = (x["points"], x["firsts"], x["total"])
        if key == prev_key:
            x["rank"] = prev_rank
        else:
            x["rank"] = idx + 1
            prev_rank = idx + 1
            prev_key = key

    ranked.sort(key=lambda x: (x["rank"], x["player"]))
    unranked.sort(key=lambda x: x["player"])

    out = []
    for x in ranked + unranked:
        out.append({
            "rank": x.get("rank") if x["ranked"] else None,
            "player": x["player"],
            "points": int(x["points"]),
            "starts": int(x["starts"]),
            "dropped": x["dropped"],
        })
    return out


def _dayord(s):
    # YYYY-MM-DD compares correctly as a string; convert to an int for sorting
    y, m, d = s.split("-")
    return int(y) * 10000 + int(m) * 100 + int(d)

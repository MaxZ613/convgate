def solve(data):
    events = data["events"]
    pts = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]

    # name -> list of entries: dict(day, pts, place, dq)
    recs = {}

    for ev in events:
        day = ev["day"]
        results = ev["results"]
        groups = {}
        for r in results:
            name = r["player"]
            place = r["place"]
            if name not in recs:
                recs[name] = []
            if place is None:
                v = 0
                if day <= half:
                    v = (v + 1) // 2
                recs[name].append({"day": day, "pts": v, "place": None, "dq": True})
            else:
                groups.setdefault(place, []).append(name)
        for place, names in groups.items():
            k = len(names)
            s = 0
            for i in range(place - 1, place - 1 + k):
                if 0 <= i < len(pts):
                    s += pts[i]
            each = s // k
            v = each
            if day <= half:
                v = (v + 1) // 2
            for name in names:
                recs[name].append({"day": day, "pts": v, "place": place, "dq": False})

    rows = []
    for name, lst in recs.items():
        dqs = [e for e in lst if e["dq"]]
        nd = [e for e in lst if not e["dq"]]
        nd.sort(key=lambda e: (e["pts"], e["day"]), reverse=True)
        r = max(0, best - len(dqs))
        counted = dqs + nd[:r]
        dropped_entries = nd[r:]
        season = sum(e["pts"] for e in counted)
        firsts = sum(1 for e in counted if (not e["dq"]) and e["place"] == 1)
        allpts = sum(e["pts"] for e in lst)
        starts = len(lst)
        dropped = sorted(e["day"] for e in dropped_entries)
        rows.append({
            "player": name,
            "points": season,
            "firsts": firsts,
            "allpts": allpts,
            "starts": starts,
            "dropped": dropped,
            "ranked": starts >= min_starts,
        })

    ranked = [x for x in rows if x["ranked"]]
    unranked = [x for x in rows if not x["ranked"]]

    ranked.sort(key=lambda x: (-x["points"], -x["firsts"], -x["allpts"], x["player"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, x in enumerate(ranked):
        key = (x["points"], x["firsts"], x["allpts"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key = key
        prev_rank = rank
        out.append({
            "rank": rank,
            "player": x["player"],
            "points": x["points"],
            "starts": x["starts"],
            "dropped": x["dropped"],
        })

    unranked.sort(key=lambda x: x["player"])
    for x in unranked:
        out.append({
            "rank": None,
            "player": x["player"],
            "points": x["points"],
            "starts": x["starts"],
            "dropped": x["dropped"],
        })

    return out

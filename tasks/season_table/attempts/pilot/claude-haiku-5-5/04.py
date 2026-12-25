from collections import Counter


def solve(data):
    events = data.get("events", [])
    pts = data.get("points", [])
    best = data.get("best", 1)
    half_until = data.get("half_until", "")
    min_starts = data.get("min_starts", 0)

    # player -> list of records (day, value, is_dq, is_first)
    recs = {}

    for ev in events:
        day = ev["day"]
        results = ev.get("results", [])
        cnt = Counter(r["place"] for r in results if r["place"] is not None)
        for r in results:
            name = r["player"]
            place = r["place"]
            if place is None:
                v = 0
                dq = True
                first = False
            else:
                k = cnt[place]
                s = 0
                for i in range(place - 1, min(len(pts), place - 1 + k)):
                    s += pts[i]
                v = s // k
                if day <= half_until:
                    v = (v + 1) // 2
                dq = False
                first = (place == 1)
            recs.setdefault(name, []).append((day, v, dq, first))

    table = []
    for name, rl in recs.items():
        starts = len(rl)
        dqs = [x for x in rl if x[2]]
        nondq = [x for x in rl if not x[2]]
        d = len(dqs)
        if d >= best:
            counted = list(dqs)
            dropped = list(nondq)
        else:
            r = best - d
            ordered = sorted(nondq, key=lambda x: (x[1], x[0]), reverse=True)
            kept = ordered[:r]
            dropped = ordered[r:]
            counted = dqs + kept
        season = sum(x[1] for x in counted)
        firsts = sum(1 for x in counted if x[3])
        allpts = sum(x[1] for x in rl)
        dropped_days = sorted(x[0] for x in dropped)
        table.append({
            "name": name,
            "points": season,
            "firsts": firsts,
            "allpts": allpts,
            "starts": starts,
            "dropped": dropped_days,
        })

    ranked = [t for t in table if t["starts"] >= min_starts]
    unranked = [t for t in table if t["starts"] < min_starts]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["allpts"], t["name"]))
    unranked.sort(key=lambda t: t["name"])

    out = []
    prev_key = None
    cur_rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["allpts"])
        if key != prev_key:
            cur_rank = i + 1
            prev_key = key
        out.append({
            "rank": cur_rank,
            "player": t["name"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })

    for t in unranked:
        out.append({
            "rank": None,
            "player": t["name"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })

    return out

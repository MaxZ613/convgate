from collections import defaultdict, Counter


def solve(data):
    points = list(data["points"])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    npts = len(points)

    def pts_at(q):
        # q is a 1-based place
        if 1 <= q <= npts:
            return points[q - 1]
        return 0

    per_player = defaultdict(list)  # name -> list of (day, pts, place)

    for ev in data.get("events", []):
        day = ev["day"]
        results = ev["results"]
        cnt = Counter(r["place"] for r in results if r["place"] is not None)
        for r in results:
            name = r["player"]
            p = r["place"]
            if p is None:
                pts = 0
            else:
                k = cnt[p]
                s = sum(pts_at(q) for q in range(p, p + k))
                pts = s // k
            if day <= half_until:
                pts = (pts + 1) // 2
            per_player[name].append((day, pts, p))

    rows = []
    for name, entries in per_player.items():
        starts = len(entries)
        dq = sum(1 for e in entries if e[2] is None)
        budget = max(0, best - dq)
        others = [e for e in entries if e[2] is not None]
        # sort by day descending, then by points descending (stable)
        others.sort(key=lambda e: e[0], reverse=True)
        others.sort(key=lambda e: e[1], reverse=True)
        taken = others[:budget]
        dropped = others[budget:]
        season = sum(e[1] for e in taken)
        firsts = sum(1 for e in taken if e[2] == 1)
        total = sum(e[1] for e in entries)
        dropped_days = sorted(e[0] for e in dropped)
        rows.append({
            "name": name,
            "points": season,
            "firsts": firsts,
            "total": total,
            "starts": starts,
            "dropped": dropped_days,
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]

    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total"], r["name"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, r in enumerate(ranked):
        key = (r["points"], r["firsts"], r["total"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key = key
        prev_rank = rank
        out.append({
            "rank": rank,
            "player": r["name"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })

    unranked.sort(key=lambda r: r["name"])
    for r in unranked:
        out.append({
            "rank": None,
            "player": r["name"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })

    return out

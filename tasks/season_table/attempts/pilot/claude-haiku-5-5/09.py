from collections import Counter


def solve(data):
    points_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    n_points = len(points_list)

    def place_points(i):
        if 1 <= i <= n_points:
            return points_list[i - 1]
        return 0

    # player -> list of entries: dict(day, pts, dq, place)
    players = {}

    for ev in data.get("events", []):
        day = ev["day"]
        results = ev.get("results", [])
        counts = Counter(r["place"] for r in results if r["place"] is not None)
        for r in results:
            name = r["player"]
            place = r["place"]
            if place is None:
                pts = 0
                dq = True
            else:
                dq = False
                k = counts[place]
                s = sum(place_points(place + j) for j in range(k))
                pts = s // k
            if day <= half_until:
                pts = (pts + 1) // 2
            players.setdefault(name, []).append(
                {"day": day, "pts": pts, "dq": dq, "place": place}
            )

    rows = []
    for name, entries in players.items():
        starts = len(entries)
        dqs = [e for e in entries if e["dq"]]
        normals = [e for e in entries if not e["dq"]]
        D = len(dqs)
        R = max(0, best - D)
        ordered = sorted(normals, key=lambda e: (e["pts"], e["day"]), reverse=True)
        kept = ordered[:R]
        dropped_entries = ordered[R:]

        season_points = sum(e["pts"] for e in kept) + sum(e["pts"] for e in dqs)
        # dqs contribute 0 points by construction
        counting = kept + dqs
        wins = sum(1 for e in counting if (not e["dq"]) and e["place"] == 1)
        total = sum(e["pts"] for e in entries)
        dropped = sorted(e["day"] for e in dropped_entries)

        rows.append({
            "name": name,
            "points": season_points,
            "wins": wins,
            "total": total,
            "starts": starts,
            "dropped": dropped,
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]

    ranked.sort(key=lambda r: (-r["points"], -r["wins"], -r["total"], r["name"]))
    unranked.sort(key=lambda r: r["name"])

    out = []
    prev_key = None
    prev_rank = 0
    for idx, r in enumerate(ranked):
        key = (r["points"], r["wins"], r["total"])
        if key != prev_key:
            prev_rank = idx + 1
            prev_key = key
        out.append({
            "rank": prev_rank,
            "player": r["name"],
            "points": int(r["points"]),
            "starts": int(r["starts"]),
            "dropped": list(r["dropped"]),
        })

    for r in unranked:
        out.append({
            "rank": None,
            "player": r["name"],
            "points": int(r["points"]),
            "starts": int(r["starts"]),
            "dropped": list(r["dropped"]),
        })

    return out

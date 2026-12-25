from collections import Counter


def solve(data):
    events = data.get("events", [])
    points = data.get("points", [])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    def base_points(i):
        if 1 <= i <= len(points):
            return points[i - 1]
        return 0

    # player -> list of entries
    players = {}

    for ev in events:
        day = ev["day"]
        results = ev["results"]
        cnt = Counter(r["place"] for r in results if r["place"] is not None)
        for r in results:
            name = r["player"]
            place = r["place"]
            if place is None:
                val = 0
                dq = True
                first = False
            else:
                k = cnt[place]
                total = sum(base_points(place + j) for j in range(k))
                val = total // k
                dq = False
                first = (place == 1)
            if day <= half_until:
                val = (val + 1) // 2
            players.setdefault(name, []).append(
                {"day": day, "pts": val, "dq": dq, "first": first}
            )

    table = []
    for name, entries in players.items():
        dqs = [e for e in entries if e["dq"]]
        others = [e for e in entries if not e["dq"]]
        rem = best - len(dqs)
        if rem < 0:
            rem = 0
        others_sorted = sorted(others, key=lambda e: (e["pts"], e["day"]), reverse=True)
        keep = others_sorted[:rem]
        drop = others_sorted[rem:]

        season = sum(e["pts"] for e in keep) + sum(e["pts"] for e in dqs)
        firsts = sum(1 for e in keep if e["first"])
        total_all = sum(e["pts"] for e in entries)
        starts = len(entries)
        dropped = sorted(e["day"] for e in drop)

        table.append({
            "name": name,
            "points": season,
            "firsts": firsts,
            "total_all": total_all,
            "starts": starts,
            "dropped": dropped,
            "ranked": starts >= min_starts,
        })

    ranked = [t for t in table if t["ranked"]]
    unranked = [t for t in table if not t["ranked"]]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"], t["name"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, t in enumerate(ranked):
        key = (-t["points"], -t["firsts"], -t["total_all"])
        if key != prev_key:
            rank = i + 1
            prev_key = key
            prev_rank = rank
        else:
            rank = prev_rank
        out.append({
            "rank": rank,
            "player": t["name"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    unranked.sort(key=lambda t: t["name"])
    for t in unranked:
        out.append({
            "rank": None,
            "player": t["name"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    return out

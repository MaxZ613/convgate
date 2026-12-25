from collections import Counter


def solve(data):
    pts_list = data["points"]
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]

    players = {}  # name -> list of result dicts

    for ev in data["events"]:
        day = ev["day"]
        results = ev["results"]
        cnt = Counter(r["place"] for r in results if r["place"] is not None)
        share = {}
        for p, k in cnt.items():
            total = 0
            for i in range(p - 1, p - 1 + k):
                if 0 <= i < len(pts_list):
                    total += pts_list[i]
            share[p] = total // k
        for r in results:
            place = r["place"]
            if place is None:
                pts = 0
                dq = True
            else:
                pts = share[place]
                dq = False
            if day <= half_until:
                pts = (pts + 1) // 2
            players.setdefault(r["player"], []).append(
                {"day": day, "pts": pts, "place": place, "dq": dq}
            )

    entries = []
    for name, res in players.items():
        starts = len(res)
        dqs = [r for r in res if r["dq"]]
        others = [r for r in res if not r["dq"]]
        slots = max(0, best - len(dqs))
        others_sorted = sorted(others, key=lambda r: (-r["pts"], r["day"]), reverse=False)
        # sort by points desc, then later day first
        others_sorted = sorted(others, key=lambda r: r["day"], reverse=True)
        others_sorted = sorted(others_sorted, key=lambda r: r["pts"], reverse=True)
        counted = dqs + others_sorted[:slots]
        dropped_list = others_sorted[slots:]

        season_points = sum(r["pts"] for r in counted)
        firsts = sum(1 for r in counted if r["place"] == 1)
        total = sum(r["pts"] for r in res)
        dropped_days = sorted(r["day"] for r in dropped_list)

        entries.append({
            "name": name,
            "points": season_points,
            "firsts": firsts,
            "total": total,
            "starts": starts,
            "dropped": dropped_days,
            "ranked": starts >= min_starts,
        })

    ranked = [e for e in entries if e["ranked"]]
    unranked = [e for e in entries if not e["ranked"]]

    ranked.sort(key=lambda e: (-e["points"], -e["firsts"], -e["total"], e["name"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, e in enumerate(ranked):
        key = (e["points"], e["firsts"], e["total"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key = key
        prev_rank = rank
        out.append({
            "rank": rank,
            "player": e["name"],
            "points": e["points"],
            "starts": e["starts"],
            "dropped": e["dropped"],
        })

    for e in sorted(unranked, key=lambda e: e["name"]):
        out.append({
            "rank": None,
            "player": e["name"],
            "points": e["points"],
            "starts": e["starts"],
            "dropped": e["dropped"],
        })

    return out

from collections import Counter


def solve(data):
    pts_list = data["points"]
    best = data["best"]
    half = data["half_until"]
    min_starts = data["min_starts"]
    n_pts = len(pts_list)

    players = {}  # name -> list of entries

    for ev in data["events"]:
        day = ev["day"]
        results = ev["results"]
        counts = Counter(r["place"] for r in results if r["place"] is not None)
        for r in results:
            name = r["player"]
            p = r["place"]
            if p is None:
                pts = 0
                dq = True
                first = False
            else:
                dq = False
                k = counts[p]
                s = 0
                for i in range(p - 1, p - 1 + k):
                    if 0 <= i < n_pts:
                        s += pts_list[i]
                pts = s // k
                first = (p == 1)
            if day <= half:
                pts = (pts + 1) // 2
            players.setdefault(name, []).append(
                {"day": day, "pts": pts, "dq": dq, "first": first}
            )

    table = []
    for name, entries in players.items():
        dqs = [e for e in entries if e["dq"]]
        others = [e for e in entries if not e["dq"]]
        others.sort(key=lambda e: (e["pts"], e["day"]), reverse=True)
        rem = max(best - len(dqs), 0)
        keep = others[:rem]
        dropped = others[rem:]
        season = sum(e["pts"] for e in keep)
        firsts = sum(1 for e in keep if e["first"])
        total = sum(e["pts"] for e in entries)
        starts = len(entries)
        dropped_days = sorted(e["day"] for e in dropped)
        table.append({
            "player": name,
            "points": season,
            "firsts": firsts,
            "total": total,
            "starts": starts,
            "dropped": dropped_days,
        })

    ranked = [t for t in table if t["starts"] >= min_starts]
    unranked = [t for t in table if t["starts"] < min_starts]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total"], t["player"]))
    unranked.sort(key=lambda t: t["player"])

    out = []
    prev_key = None
    prev_rank = 0
    for idx, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total"])
        if key != prev_key:
            rank = idx + 1
            prev_key = key
            prev_rank = rank
        else:
            rank = prev_rank
        out.append({
            "rank": rank,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    for t in unranked:
        out.append({
            "rank": None,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    return out

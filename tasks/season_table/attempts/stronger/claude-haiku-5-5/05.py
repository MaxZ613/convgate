from datetime import date


def solve(data):
    events = data.get("events", [])
    points = data.get("points", [])
    best = data.get("best", 0)
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data.get("min_starts", 0)

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Gather results per player: list of dicts
    players = {}
    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", [])
        # group by place for tie sharing
        place_groups = {}
        for r in results:
            p = r["place"]
            if p is None:
                continue
            place_groups.setdefault(p, []).append(r)
        for r in results:
            name = r["player"]
            place = r["place"]
            if place is None:
                pts = 0
                disq = True
            else:
                disq = False
                group = place_groups[place]
                n = len(group)
                total = sum(base_points(place + k) for k in range(n))
                pts = total // n
            if not disq and day <= half_until:
                pts = (pts + 1) // 2
            is_first = (place == 1)
            players.setdefault(name, []).append({
                "day": day,
                "pts": pts,
                "disq": disq,
                "first": is_first and not disq,
            })

    table = []
    for name, res in players.items():
        starts = len(res)
        disqs = [x for x in res if x["disq"]]
        others = [x for x in res if not x["disq"]]
        # Disqualifications always count; they use up slots
        slots = max(best - len(disqs), 0)
        # Sort others: most points first, later day first on ties
        others_sorted = sorted(others, key=lambda x: (-x["pts"], -x["day"].toordinal()))
        counted_others = others_sorted[:slots]
        dropped_others = others_sorted[slots:]
        counted = disqs + counted_others
        if len(disqs) > best:
            # All disqualifications kept even beyond best; no others counted
            counted = disqs
            dropped_others = others_sorted
        season_points = sum(x["pts"] for x in counted)
        firsts = sum(1 for x in counted if x["first"])
        total_all = sum(x["pts"] for x in res)
        dropped_days = sorted(x["day"] for x in dropped_others)
        table.append({
            "player": name,
            "points": season_points,
            "firsts": firsts,
            "total_all": total_all,
            "starts": starts,
            "dropped": [d.isoformat() for d in dropped_days],
        })

    ranked = [t for t in table if t["starts"] >= min_starts]
    unranked = [t for t in table if t["starts"] < min_starts]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"]))

    out = []
    prev_key = None
    rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total_all"])
        if key != prev_key:
            rank = i + 1
            prev_key = key
        out.append((rank, t))
    # Alphabetical within shared ranks
    out.sort(key=lambda rt: (rt[0], rt[1]["player"]))

    result = []
    for rank, t in out:
        result.append({
            "rank": rank,
            "player": t["player"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })
    for t in sorted(unranked, key=lambda t: t["player"]):
        result.append({
            "rank": None,
            "player": t["player"],
            "points": int(t["points"]),
            "starts": int(t["starts"]),
            "dropped": t["dropped"],
        })
    return result

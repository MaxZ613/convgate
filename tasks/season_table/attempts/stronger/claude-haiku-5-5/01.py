from datetime import date


def solve(data):
    events = data.get("events", []) or []
    points = data.get("points", []) or []
    best = data["best"]
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data["min_starts"]

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Per player: list of records
    # record: dict(day, pts, disq, first)
    players = {}

    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", []) or []
        # group by place among non-disqualified
        groups = {}
        for r in results:
            if r["place"] is not None:
                groups.setdefault(r["place"], []).append(r["player"])
        # compute shared points per player
        share = {}
        for place, names in groups.items():
            total = 0
            for k in range(len(names)):
                total += base_points(place + k)
            n = len(names)
            each = total // n
            for nm in names:
                share[nm] = each
        for r in results:
            name = r["player"]
            disq = r["place"] is None
            if disq:
                pts = 0
            else:
                pts = share.get(name, 0)
            if day <= half_until:
                pts = -(-pts // 2)
            first = (not disq) and r["place"] == 1
            players.setdefault(name, []).append(
                {"day": day, "pts": pts, "disq": disq, "first": first}
            )

    table = []
    for name, recs in players.items():
        starts = len(recs)
        disqs = [x for x in recs if x["disq"]]
        others = [x for x in recs if not x["disq"]]
        # choose which to keep
        slots = max(best - len(disqs), 0)
        # sort others by points desc, then day desc
        others_sorted = sorted(others, key=lambda x: (-x["pts"], -x["day"].toordinal()))
        if len(recs) <= best:
            kept_others = others
            dropped_others = []
        else:
            if len(disqs) >= best:
                # all disqualifications counted (never dropped), no others kept
                kept_others = []
                dropped_others = others
            else:
                kept_others = others_sorted[:slots]
                dropped_others = others_sorted[slots:]
        # when len(recs) <= best, all counted; disqs also counted
        counted = disqs + kept_others
        season = sum(x["pts"] for x in counted)
        firsts = sum(1 for x in counted if x["first"])
        total_all = sum(x["pts"] for x in recs)
        dropped_days = sorted(x["day"] for x in dropped_others)
        table.append({
            "player": name,
            "points": season,
            "starts": starts,
            "firsts": firsts,
            "total_all": total_all,
            "dropped": [d.isoformat() for d in dropped_days],
        })

    ranked = [t for t in table if t["starts"] >= min_starts]
    unranked = [t for t in table if t["starts"] < min_starts]

    ranked.sort(key=lambda t: (-t["points"], -t["firsts"], -t["total_all"], t["player"]))

    out = []
    prev_key = None
    prev_rank = 0
    for i, t in enumerate(ranked):
        key = (t["points"], t["firsts"], t["total_all"])
        if key == prev_key:
            rank = prev_rank
        else:
            rank = i + 1
        prev_key = key
        prev_rank = rank
        out.append({
            "rank": rank,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    for t in sorted(unranked, key=lambda t: t["player"]):
        out.append({
            "rank": None,
            "player": t["player"],
            "points": t["points"],
            "starts": t["starts"],
            "dropped": t["dropped"],
        })

    return out

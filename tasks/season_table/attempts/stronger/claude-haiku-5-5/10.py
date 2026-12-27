from datetime import date


def solve(data):
    events = data.get("events", []) or []
    points = data.get("points", []) or []
    best = data.get("best", 0)
    half_until = date.fromisoformat(data["half_until"])
    min_starts = data.get("min_starts", 0)

    def base_points(place):
        if place is None:
            return 0
        if 1 <= place <= len(points):
            return points[place - 1]
        return 0

    # Group results by place within each event to compute shared points.
    players = {}  # name -> list of entry dicts
    for ev in events:
        day = date.fromisoformat(ev["day"])
        results = ev.get("results", []) or []
        # Group non-disqualified results by place
        by_place = {}
        for r in results:
            if r.get("place") is not None:
                by_place.setdefault(r["place"], []).append(r)
        # Compute per-player point value for this event
        for place, group in by_place.items():
            k = len(group)
            total = sum(base_points(place + i) for i in range(k))
            share = total // k
            for r in group:
                players.setdefault(r["player"], []).append({
                    "day": day,
                    "place": place,
                    "dq": False,
                    "pts": share,
                    "event_pts_raw": share,
                })
        for r in results:
            if r.get("place") is None:
                players.setdefault(r["player"], []).append({
                    "day": day,
                    "place": None,
                    "dq": True,
                    "pts": 0,
                    "event_pts_raw": 0,
                })

    # Apply half-season adjustment
    for name, entries in players.items():
        for e in entries:
            if e["day"] <= half_until and not e["dq"]:
                e["pts"] = (e["pts"] + 1) // 2

    rows = []
    for name, entries in players.items():
        starts = len(entries)
        total_all_pts = sum(e["pts"] for e in entries)
        dqs = [e for e in entries if e["dq"]]
        non_dq = [e for e in entries if not e["dq"]]

        # Determine counted set
        if starts <= best:
            counted_ids = set(range(len(entries)))
        else:
            counted_ids = set()
            dq_idx = [i for i, e in enumerate(entries) if e["dq"]]
            # DQs always count; they use up slots
            if len(dq_idx) >= best:
                # all of best slots used by DQs; dq's still all count
                counted_ids = set(dq_idx)
            else:
                counted_ids = set(dq_idx)
                remaining = best - len(dq_idx)
                non_dq_idx = [i for i, e in enumerate(entries) if not e["dq"]]
                # sort by points desc, then later day first
                non_dq_idx.sort(key=lambda i: (-entries[i]["pts"], -entries[i]["day"].toordinal()))
                counted_ids.update(non_dq_idx[:remaining])

        dropped_days = sorted(
            entries[i]["day"] for i in range(len(entries)) if i not in counted_ids
        )
        season_pts = sum(entries[i]["pts"] for i in counted_ids)
        firsts = sum(
            1 for i in counted_ids
            if not entries[i]["dq"] and entries[i]["place"] == 1
        )
        rows.append({
            "player": name,
            "points": season_pts,
            "starts": starts,
            "firsts": firsts,
            "total_all": total_all_pts,
            "dropped": [d.isoformat() for d in dropped_days],
        })

    ranked = [r for r in rows if r["starts"] >= min_starts]
    unranked = [r for r in rows if r["starts"] < min_starts]

    ranked.sort(key=lambda r: (-r["points"], -r["firsts"], -r["total_all"], r["player"]))

    out = []
    prev_key = None
    current_rank = 0
    for idx, r in enumerate(ranked):
        key = (r["points"], r["firsts"], r["total_all"])
        if key != prev_key:
            current_rank = idx + 1
            prev_key = key
        out.append({
            "rank": current_rank,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })

    unranked.sort(key=lambda r: r["player"])
    for r in unranked:
        out.append({
            "rank": None,
            "player": r["player"],
            "points": r["points"],
            "starts": r["starts"],
            "dropped": r["dropped"],
        })

    return out

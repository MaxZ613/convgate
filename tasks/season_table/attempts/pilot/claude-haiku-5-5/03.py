from collections import defaultdict


def solve(data):
    events = data.get("events", [])
    points = data.get("points", [])
    best = data["best"]
    half_until = data["half_until"]
    min_starts = data["min_starts"]
    npts = len(points)

    # player -> list of records (day, pts, is_dq, place)
    records = defaultdict(list)

    for ev in events:
        day = ev["day"]
        results = ev["results"]
        count_at = defaultdict(int)
        for r in results:
            if r["place"] is not None:
                count_at[r["place"]] += 1
        for r in results:
            p = r["place"]
            if p is None:
                pts = 0
                is_dq = True
            else:
                is_dq = False
                k = count_at[p]
                total = 0
                for i in range(p, p + k):
                    if 1 <= i <= npts:
                        total += points[i - 1]
                pts = total // k
                if day <= half_until:
                    pts = (pts + 1) // 2
            records[r["player"]].append((day, pts, is_dq, p))

    entries = []
    for name, recs in records.items():
        dq_count = sum(1 for rec in recs if rec[2])
        rem = max(0, best - dq_count)
        nondq = [rec for rec in recs if not rec[2]]
        # points descending, then later day first
        nondq.sort(key=lambda rec: (rec[1], rec[0]), reverse=True)
        counted = nondq[:rem]
        dropped_recs = nondq[rem:]
        dropped = sorted(rec[0] for rec in dropped_recs)
        season = sum(rec[1] for rec in counted)
        firsts = sum(1 for rec in counted if rec[3] == 1)
        total_all = sum(rec[1] for rec in recs)
        starts = len(recs)
        entries.append({
            "name": name,
            "season": season,
            "firsts": firsts,
            "total": total_all,
            "starts": starts,
            "dropped": dropped,
        })

    ranked = [e for e in entries if e["starts"] >= min_starts]
    unranked = [e for e in entries if e["starts"] < min_starts]

    ranked.sort(key=lambda e: (-e["season"], -e["firsts"], -e["total"], e["name"]))
    unranked.sort(key=lambda e: e["name"])

    out = []
    prev_key = None
    cur_rank = 0
    for idx, e in enumerate(ranked):
        key = (e["season"], e["firsts"], e["total"])
        if key != prev_key:
            cur_rank = idx + 1
            prev_key = key
        out.append({
            "rank": cur_rank,
            "player": e["name"],
            "points": int(e["season"]),
            "starts": int(e["starts"]),
            "dropped": e["dropped"],
        })

    for e in unranked:
        out.append({
            "rank": None,
            "player": e["name"],
            "points": int(e["season"]),
            "starts": int(e["starts"]),
            "dropped": e["dropped"],
        })

    return out

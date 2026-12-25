import datetime as dt


def solve(data):
    EPOCH = dt.datetime(1970, 1, 1)
    DAY = 86400

    def parse_off(off):
        sign = 1 if off[0] == '+' else -1
        h = int(off[1:3])
        m = int(off[4:6])
        return sign * (h * 3600 + m * 60)

    def parse_time(s):
        naive = dt.datetime.fromisoformat(s[:19])
        local_secs = int((naive - EPOCH).total_seconds())
        return local_secs - parse_off(s[19:])

    obs_until = parse_time(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_off = {}
    for u in data.get("users", []):
        user_off[u["id"]] = parse_off(u["utc_offset"])

    closing = {}
    acts = {}
    for ev in data.get("events", []):
        uid = ev["user"]
        t = parse_time(ev["at"])
        typ = ev["type"]
        if typ in closing_types:
            if uid not in closing or t < closing[uid]:
                closing[uid] = t
        if typ in activity_types:
            acts.setdefault(uid, []).append(t)

    # per-week aggregates
    agg = {}  # sunday date -> {"users": int, "obs": [..], "ret": [..]}
    nd = len(days)

    for uid, off in user_off.items():
        end = obs_until
        if uid in closing and closing[uid] < end:
            end = closing[uid]
        times = sorted(t for t in acts.get(uid, []) if t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]

        local = EPOCH + dt.timedelta(seconds=start + off)
        d = local.date()
        sunday = d - dt.timedelta(days=(d.weekday() + 1) % 7)

        if sunday not in agg:
            agg[sunday] = {"users": 0, "obs": [0] * nd, "ret": [0] * nd}
        rec = agg[sunday]
        rec["users"] += 1

        for i, n in enumerate(days):
            day_start = start + n * DAY
            day_end = day_start + DAY
            if day_end <= end:
                rec["obs"][i] += 1
                for r in returns:
                    if day_start <= r < day_end:
                        rec["ret"][i] += 1
                        break

    if not agg:
        return []

    first = min(agg)
    last = max(agg)
    out = []
    cur = first
    while cur <= last:
        rec = agg.get(cur)
        retention = []
        for i, n in enumerate(days):
            if rec is None:
                o = 0
                r = 0
                users = 0
            else:
                o = rec["obs"][i]
                r = rec["ret"][i]
            rate = (r * 10000 // o) if o > 0 else None
            retention.append({"day": n, "observed": o, "retained": r, "rate": rate})
        out.append({
            "week": cur.isoformat(),
            "users": rec["users"] if rec is not None else 0,
            "retention": retention,
        })
        cur = cur + dt.timedelta(days=7)
    return out

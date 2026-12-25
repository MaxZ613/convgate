from datetime import datetime, timedelta, timezone

def solve(data):
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)

    def parse(s):
        dt = datetime.fromisoformat(s)
        return int((dt - epoch).total_seconds())

    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        h, m = int(s[1:3]), int(s[4:6])
        return sign * (h * 3600 + m * 60)

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    ev = {}
    for e in data["events"]:
        ev.setdefault(e["user"], []).append((parse(e["at"]), e["type"]))

    cohorts = {}  # week date -> list of (start, end, returns)
    base = datetime(1970, 1, 1)
    for u in data["users"]:
        evs = ev.get(u["id"], [])
        end = obs
        for t, ty in evs:
            if ty in clo and t < end:
                end = t
        times = sorted(t for t, ty in evs if ty in act and t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        off = parse_off(u["utc_offset"])
        local = base + timedelta(seconds=start + off)
        d = local.date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        cohorts.setdefault(sunday, []).append((start, end, returns))

    if not cohorts:
        return []

    lo = min(cohorts)
    hi = max(cohorts)
    result = []
    w = lo
    while w <= hi:
        users = cohorts.get(w, [])
        retention = []
        for n in days:
            observed = 0
            retained = 0
            for start, end, returns in users:
                b = start + n * 86400
                e = b + 86400
                if e <= end:
                    observed += 1
                    if any(b <= t < e for t in returns):
                        retained += 1
            rate = retained * 10000 // observed if observed else None
            retention.append({"day": n, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": w.isoformat(), "users": len(users),
                       "retention": retention})
        w += timedelta(days=7)
    return result

from datetime import datetime, timedelta, date, timezone

def solve(data):
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    one = timedelta(seconds=1)

    def parse(s):
        dt = datetime.fromisoformat(s)
        return (dt - epoch) // one

    def off(s):
        sign = -1 if s[0] == '-' else 1
        h = int(s[1:3])
        m = int(s[4:6])
        return sign * (h * 3600 + m * 60)

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    ev_by_user = {}
    for e in data["events"]:
        ev_by_user.setdefault(e["user"], []).append((parse(e["at"]), e["type"]))

    cohorts = {}  # sunday day number -> list of (start, returns, end)
    for u in data["users"]:
        evs = ev_by_user.get(u["id"], [])
        end = obs
        for t, ty in evs:
            if ty in clo and t < end:
                end = t
        times = sorted(t for t, ty in evs if ty in act and t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        local = start + off(u["utc_offset"])
        d = local // 86400
        sunday = d - (d + 4) % 7
        cohorts.setdefault(sunday, []).append((start, returns, end))

    if not cohorts:
        return []

    base = date(1970, 1, 1)
    result = []
    lo = min(cohorts)
    hi = max(cohorts)
    w = lo
    while w <= hi:
        users = cohorts.get(w, [])
        ret = []
        for n in days:
            observed = 0
            retained = 0
            for start, returns, end in users:
                b = start + n * 86400
                e = b + 86400
                if e <= end:
                    observed += 1
                    if any(b <= r < e for r in returns):
                        retained += 1
            rate = retained * 10000 // observed if observed else None
            ret.append({"day": n, "observed": observed, "retained": retained, "rate": rate})
        result.append({"week": (base + timedelta(days=w)).isoformat(),
                       "users": len(users), "retention": ret})
        w += 7
    return result

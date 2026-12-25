from datetime import datetime, timedelta, date

def solve(data):
    def parse(s):
        dt = datetime.fromisoformat(s)
        return int(dt.timestamp())

    def off(s):
        sign = -1 if s[0] == '-' else 1
        return sign * (int(s[1:3]) * 3600 + int(s[4:6]) * 60)

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    by_user = {}
    for e in data["events"]:
        by_user.setdefault(e["user"], []).append((parse(e["at"]), e["type"]))

    epoch = datetime(1970, 1, 1)
    cohorts = {}  # week date -> list of (start, end, returns)
    for u in data["users"]:
        evs = by_user.get(u["id"], [])
        end = obs
        for t, ty in evs:
            if ty in clo and t < end:
                end = t
        times = sorted(t for t, ty in evs if ty in act and t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        local = epoch + timedelta(seconds=start + off(u["utc_offset"]))
        d = local.date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        cohorts.setdefault(sunday, []).append((start, end, returns))

    if not cohorts:
        return []
    cur = min(cohorts)
    last = max(cohorts)
    result = []
    while cur <= last:
        members = cohorts.get(cur, [])
        retention = []
        for n in days:
            observed = 0
            retained = 0
            for start, end, returns in members:
                b = start + n * 86400
                e = b + 86400
                if e <= end:
                    observed += 1
                    if any(b <= r < e for r in returns):
                        retained += 1
            rate = retained * 10000 // observed if observed else None
            retention.append({"day": n, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": cur.isoformat(), "users": len(members),
                       "retention": retention})
        cur += timedelta(days=7)
    return result

from datetime import datetime, timedelta, timezone

def solve(data):
    EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

    def parse(s):
        dt = datetime.fromisoformat(s)
        return int((dt - EPOCH).total_seconds())

    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        h, m = s[1:].split(':')
        return sign * (int(h) * 3600 + int(m) * 60)

    obs = parse(data["observed_until"])
    act = set(data.get("activity_types", []))
    clo = set(data.get("closing_types", []))
    days = data["days"]

    by_user = {}
    for e in data.get("events", []):
        by_user.setdefault(e["user"], []).append((e["type"], parse(e["at"])))

    cohorts = {}  # sunday date -> list of (start, returns, end)
    for u in data["users"]:
        evs = by_user.get(u["id"], [])
        end = obs
        for t, at in evs:
            if t in clo and at < end:
                end = at
        times = sorted(at for t, at in evs if t in act and at < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        off = parse_off(u["utc_offset"])
        local = datetime(1970, 1, 1) + timedelta(seconds=start + off)
        d = local.date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        cohorts.setdefault(sunday, []).append((start, returns, end))

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    cur = first
    while cur <= last:
        users = cohorts.get(cur, [])
        retention = []
        for n in days:
            observed = 0
            retained = 0
            for start, returns, end in users:
                lo = start + n * 86400
                hi = lo + 86400
                if hi <= end:
                    observed += 1
                    if any(lo <= r < hi for r in returns):
                        retained += 1
            rate = None if observed == 0 else retained * 10000 // observed
            retention.append({"day": n, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": cur.isoformat(), "users": len(users),
                       "retention": retention})
        cur += timedelta(days=7)
    return result

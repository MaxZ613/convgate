from datetime import datetime, timedelta, timezone

def solve(data):
    EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

    def parse(s):
        dt = datetime.fromisoformat(s)
        td = dt - EPOCH
        return td.days * 86400 + td.seconds

    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        return sign * (int(s[1:3]) * 3600 + int(s[4:6]) * 60)

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    by_user = {}
    for e in data["events"]:
        by_user.setdefault(e["user"], []).append((e["type"], parse(e["at"])))

    cohorts = {}  # ordinal of sunday -> list of (start, returns, end)
    base = datetime(1970, 1, 1)
    for u in data["users"]:
        evs = by_user.get(u["id"], [])
        end = obs
        for t, s in evs:
            if t in clo and s < end:
                end = s
        times = sorted(s for t, s in evs if t in act and s < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        off = parse_off(u["utc_offset"])
        local = base + timedelta(seconds=start + off)
        d = local.date()
        back = (d.weekday() + 1) % 7
        sunday = d.toordinal() - back
        cohorts.setdefault(sunday, []).append((start, returns, end))

    if not cohorts:
        return []

    result = []
    for w in range(min(cohorts), max(cohorts) + 1):
        users = cohorts.get(w, [])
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
            rate = retained * 10000 // observed if observed else None
            retention.append({"day": n, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": datetime.fromordinal(w).date().isoformat(),
                       "users": len(users),
                       "retention": retention})
    return result

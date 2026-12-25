from datetime import datetime, timedelta, date

def solve(data):
    def off_secs(s):
        sign = -1 if s[0] == '-' else 1
        return sign * (int(s[1:3]) * 3600 + int(s[4:6]) * 60)

    epoch = datetime(1970, 1, 1)

    def parse(s):
        dt = datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                      int(s[11:13]), int(s[14:16]), int(s[17:19]))
        secs = (dt - epoch) // timedelta(seconds=1)
        return secs - off_secs(s[19:])

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    by_user = {}
    for e in data["events"]:
        by_user.setdefault(e["user"], []).append((parse(e["at"]), e["type"]))

    cohorts = {}  # sunday date -> list of (start, returns, end)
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
        local = epoch + timedelta(seconds=start + off_secs(u["utc_offset"]))
        d = local.date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        cohorts.setdefault(sunday, []).append((start, returns, end))

    if not cohorts:
        return []

    cur = min(cohorts)
    last = max(cohorts)
    res = []
    while cur <= last:
        users = cohorts.get(cur, [])
        ret = []
        for n in days:
            observed = 0
            retained = 0
            for start, returns, end in users:
                b = start + n * 86400
                f = b + 86400
                if f <= end:
                    observed += 1
                    if any(b <= t < f for t in returns):
                        retained += 1
            rate = retained * 10000 // observed if observed else None
            ret.append({"day": n, "observed": observed,
                        "retained": retained, "rate": rate})
        res.append({"week": cur.isoformat(), "users": len(users),
                    "retention": ret})
        cur += timedelta(days=7)
    return res

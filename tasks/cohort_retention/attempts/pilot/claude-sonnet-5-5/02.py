from datetime import date, timedelta

def solve(data):
    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        return sign * (int(s[1:3]) * 3600 + int(s[4:6]) * 60)

    def parse(s):
        d = date(int(s[0:4]), int(s[5:7]), int(s[8:10]))
        secs = int(s[11:13]) * 3600 + int(s[14:16]) * 60 + int(s[17:19])
        return d.toordinal() * 86400 + secs - parse_off(s[19:])

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    ev = {}
    for e in data["events"]:
        ev.setdefault(e["user"], []).append((e["type"], parse(e["at"])))

    cohorts = {}  # ordinal of Sunday -> list of (start, end, returns)
    for u in data["users"]:
        lst = ev.get(u["id"], [])
        end = obs
        for t, a in lst:
            if t in clo and a < end:
                end = a
        times = sorted(a for t, a in lst if t in act and a < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        local = start + parse_off(u["utc_offset"])
        od = local // 86400
        d = date.fromordinal(od)
        sunday = od - ((d.weekday() + 1) % 7)
        cohorts.setdefault(sunday, []).append((start, end, returns))

    if not cohorts:
        return []
    lo = min(cohorts)
    hi = max(cohorts)
    res = []
    w = lo
    while w <= hi:
        users = cohorts.get(w, [])
        ret = []
        for n in days:
            observed = 0
            retained = 0
            for start, end, returns in users:
                b = start + n * 86400
                e = b + 86400
                if e <= end:
                    observed += 1
                    if any(b <= r < e for r in returns):
                        retained += 1
            rate = retained * 10000 // observed if observed else None
            ret.append({"day": n, "observed": observed, "retained": retained, "rate": rate})
        res.append({"week": date.fromordinal(w).isoformat(), "users": len(users), "retention": ret})
        w += 7
    return res

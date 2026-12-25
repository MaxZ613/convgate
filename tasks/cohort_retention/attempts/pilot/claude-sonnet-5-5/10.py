from datetime import datetime, timedelta, date

def solve(data):
    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        h = int(s[1:3]); m = int(s[4:6])
        return sign * (h * 3600 + m * 60)

    epoch = datetime(1970, 1, 1)

    def parse(t):
        dt = datetime(int(t[0:4]), int(t[5:7]), int(t[8:10]),
                      int(t[11:13]), int(t[14:16]), int(t[17:19]))
        secs = int((dt - epoch).total_seconds())
        return secs - parse_off(t[19:])

    obs = parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]

    by_user = {}
    for e in data["events"]:
        by_user.setdefault(e["user"], []).append((parse(e["at"]), e["type"]))

    cohorts = {}  # sunday day index -> list of (start, returns, end)
    for u in data["users"]:
        evs = by_user.get(u["id"], [])
        end = obs
        for t, ty in evs:
            if ty in clo and t < end:
                end = t
        acts = sorted(t for t, ty in evs if ty in act and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]
        local = start + parse_off(u["utc_offset"])
        d = local // 86400
        sunday = d - (d + 4) % 7
        cohorts.setdefault(sunday, []).append((start, returns, end))

    if not cohorts:
        return []
    lo = min(cohorts); hi = max(cohorts)
    base = date(1970, 1, 1)
    result = []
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
            rate = None if observed == 0 else retained * 10000 // observed
            ret.append({"day": n, "observed": observed, "retained": retained, "rate": rate})
        result.append({"week": (base + timedelta(days=w)).isoformat(),
                       "users": len(users), "retention": ret})
        w += 7
    return result

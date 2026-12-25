from datetime import datetime, timedelta

EPOCH = datetime(1970, 1, 1)


def _off(s):
    sign = -1 if s[0] == '-' else 1
    return sign * (int(s[1:3]) * 3600 + int(s[4:6]) * 60)


def _parse(s):
    dt = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    d = dt - EPOCH
    secs = d.days * 86400 + d.seconds
    return secs - _off(s[19:])


def solve(data):
    obs = _parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]
    offs = {u["id"]: _off(u["utc_offset"]) for u in data["users"]}
    evs = {u["id"]: [] for u in data["users"]}
    for e in data["events"]:
        evs.setdefault(e["user"], []).append((_parse(e["at"]), e["type"]))

    cohorts = {}  # date -> list of (start, returns, end)
    for uid, lst in evs.items():
        if uid not in offs:
            continue
        end = obs
        for t, ty in lst:
            if ty in clo and t < end:
                end = t
        times = sorted(t for t, ty in lst if ty in act and t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        local = EPOCH + timedelta(seconds=start + offs[uid])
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
        ret = []
        for n in days:
            o = 0
            r = 0
            for start, returns, end in users:
                lo = start + n * 86400
                hi = lo + 86400
                if hi <= end:
                    o += 1
                    if any(lo <= t < hi for t in returns):
                        r += 1
            ret.append({"day": n, "observed": o, "retained": r,
                        "rate": (r * 10000 // o) if o else None})
        result.append({"week": cur.isoformat(), "users": len(users),
                       "retention": ret})
        cur += timedelta(days=7)
    return result

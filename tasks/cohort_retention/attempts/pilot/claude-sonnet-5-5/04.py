from datetime import datetime, timedelta, date

def _parse_off(s):
    sign = -1 if s[0] == '-' else 1
    h = int(s[1:3]); m = int(s[4:6])
    return sign * (h * 3600 + m * 60)

def _parse(s):
    dt = datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                  int(s[11:13]), int(s[14:16]), int(s[17:19]))
    off = _parse_off(s[19:])
    return dt - timedelta(seconds=off)

def solve(data):
    obs = _parse(data["observed_until"])
    act = set(data["activity_types"])
    clo = set(data["closing_types"])
    days = data["days"]
    users = data["users"]

    by_user = {}
    for e in data["events"]:
        by_user.setdefault(e["user"], []).append((_parse(e["at"]), e["type"]))

    cohorts = {}  # sunday date -> list of (start, returns, end)
    for u in users:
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
        local = start + timedelta(seconds=_parse_off(u["utc_offset"]))
        d = local.date()
        back = (d.weekday() + 1) % 7
        sunday = d - timedelta(days=back)
        cohorts.setdefault(sunday, []).append((start, returns, end))

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    cur = first
    while cur <= last:
        members = cohorts.get(cur, [])
        retention = []
        for n in days:
            observed = 0
            retained = 0
            for start, returns, end in members:
                ds = start + timedelta(days=n)
                de = start + timedelta(days=n + 1)
                if de <= end:
                    observed += 1
                    if any(ds <= r < de for r in returns):
                        retained += 1
            rate = retained * 10000 // observed if observed else None
            retention.append({"day": n, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": cur.isoformat(), "users": len(members),
                       "retention": retention})
        cur += timedelta(days=7)
    return result

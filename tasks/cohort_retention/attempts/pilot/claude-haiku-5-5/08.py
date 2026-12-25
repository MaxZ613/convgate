from datetime import datetime, timedelta, date
from collections import defaultdict

def solve(data):
    EP = datetime(1970, 1, 1)
    SEC = timedelta(seconds=1)
    DAY = 86400

    def off(s):
        sign = -1 if s[0] == '-' else 1
        h = int(s[1:3])
        m = int(s[4:6])
        return sign * (h * 3600 + m * 60)

    def parse(s):
        naive = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        loc = (naive - EP) // SEC
        return loc - off(s[19:])

    obs = parse(data["observed_until"])
    act = set(data.get("activity_types", []))
    clo = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_off = {}
    for u in data.get("users", []):
        user_off[u["id"]] = off(u["utc_offset"])

    ev_by_user = defaultdict(list)
    for e in data.get("events", []):
        ev_by_user[e["user"]].append((parse(e["at"]), e["type"]))

    cohorts = {}  # sunday date -> dict

    for uid, uoff in user_off.items():
        evs = ev_by_user.get(uid, [])
        end = obs
        for t, ty in evs:
            if ty in clo and t < end:
                end = t
        acts = sorted(t for t, ty in evs if ty in act and t < end)
        if not acts:
            continue
        start = acts[0]
        rets = acts[1:]

        local = start + uoff
        d = (EP + timedelta(seconds=local)).date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        c = cohorts.get(sunday)
        if c is None:
            c = {"users": 0, "obs": [0] * len(days), "ret": [0] * len(days)}
            cohorts[sunday] = c
        c["users"] += 1

        for j, N in enumerate(days):
            ds = start + N * DAY
            de = ds + DAY
            if de <= end:
                c["obs"][j] += 1
                if any(ds <= t < de for t in rets):
                    c["ret"][j] += 1

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    w = first
    while w <= last:
        c = cohorts.get(w)
        entry_users = c["users"] if c else 0
        retention = []
        for j, N in enumerate(days):
            if c:
                o = c["obs"][j]
                r = c["ret"][j]
            else:
                o = 0
                r = 0
            rate = (r * 10000 // o) if o > 0 else None
            retention.append({"day": N, "observed": o, "retained": r, "rate": rate})
        result.append({
            "week": w.isoformat(),
            "users": entry_users,
            "retention": retention,
        })
        w = w + timedelta(days=7)
    return result

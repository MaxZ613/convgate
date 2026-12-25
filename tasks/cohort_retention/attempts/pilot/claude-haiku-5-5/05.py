from datetime import date, timedelta

_EPOCH = date(1970, 1, 1)
_DAY = 86400


def _parse_off(s):
    sign = -1 if s[0] == '-' else 1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * (hh * 3600 + mm * 60)


def _parse_t(s):
    y = int(s[0:4])
    mo = int(s[5:7])
    d = int(s[8:10])
    H = int(s[11:13])
    M = int(s[14:16])
    S = int(s[17:19])
    naive = (date(y, mo, d) - _EPOCH).days * _DAY + H * 3600 + M * 60 + S
    return naive - _parse_off(s[19:])


def solve(data):
    obs = _parse_t(data["observed_until"])
    act_types = set(data.get("activity_types", []))
    close_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    users = data.get("users", [])
    events = data.get("events", [])

    closing_min = {}
    acts = {}
    for ev in events:
        uid = ev["user"]
        t = _parse_t(ev["at"])
        typ = ev["type"]
        if typ in close_types:
            if uid not in closing_min or t < closing_min[uid]:
                closing_min[uid] = t
        if typ in act_types:
            acts.setdefault(uid, []).append(t)

    cohorts = {}  # sunday date -> list of (S, E, returns)
    for u in users:
        uid = u["id"]
        off = _parse_off(u["utc_offset"])
        E = obs
        if uid in closing_min and closing_min[uid] < E:
            E = closing_min[uid]
        lst = sorted(t for t in acts.get(uid, []) if t < E)
        if not lst:
            continue
        S = lst[0]
        returns = lst[1:]
        local_day = (S + off) // _DAY
        ld = _EPOCH + timedelta(days=local_day)
        sunday = ld - timedelta(days=(ld.weekday() + 1) % 7)
        cohorts.setdefault(sunday, []).append((S, E, returns))

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    w = first
    while w <= last:
        members = cohorts.get(w, [])
        retention = []
        for N in days:
            observed = 0
            retained = 0
            for (S, E, returns) in members:
                start = S + N * _DAY
                end = start + _DAY
                if end <= E:
                    observed += 1
                    for r in returns:
                        if start <= r < end:
                            retained += 1
                            break
            rate = None if observed == 0 else (retained * 10000) // observed
            retention.append({
                "day": N,
                "observed": observed,
                "retained": retained,
                "rate": rate,
            })
        result.append({
            "week": w.isoformat(),
            "users": len(members),
            "retention": retention,
        })
        w = w + timedelta(days=7)
    return result

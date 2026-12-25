from datetime import datetime, timedelta, date

_EPOCH = datetime(1970, 1, 1)


def _parse_off(s):
    # "+HH:MM" or "-HH:MM" -> seconds
    sign = -1 if s[0] == '-' else 1
    h = int(s[1:3])
    m = int(s[4:6])
    return sign * (h * 3600 + m * 60)


def _parse_time(s):
    # "YYYY-MM-DDTHH:MM:SS(+|-)HH:MM" -> UTC epoch seconds
    base = s[:19]
    off = _parse_off(s[19:])
    naive = datetime.fromisoformat(base)
    d = naive - _EPOCH
    return d.days * 86400 + d.seconds - off


def solve(data):
    obs = _parse_time(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    users = data.get("users", [])
    uoff = {}
    for u in users:
        uoff[u["id"]] = _parse_off(u["utc_offset"])

    # Group events per user
    user_events = {uid: [] for uid in uoff}
    for ev in data.get("events", []):
        uid = ev.get("user")
        if uid not in user_events:
            continue
        user_events[uid].append((_parse_time(ev["at"]), ev["type"]))

    cohorts = {}  # sunday ordinal -> list of per-user results
    for uid in uoff:
        evs = user_events[uid]
        E = obs
        for t, typ in evs:
            if typ in closing_types and t < E:
                E = t
        acts = sorted(t for t, typ in evs if typ in activity_types and t < E)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]  # remove one copy of start
        # Local calendar date of start
        local = start + uoff[uid]
        ld = (_EPOCH + timedelta(seconds=local)).date()
        back = (ld.weekday() + 1) % 7
        sunday = ld - timedelta(days=back)
        key = sunday.toordinal()

        per_day = []
        for N in days:
            lo = start + N * 86400
            hi = lo + 86400
            observed = hi <= E
            retained = observed and any(lo <= r < hi for r in returns)
            per_day.append((observed, retained))
        cohorts.setdefault(key, []).append(per_day)

    if not cohorts:
        return []

    kmin = min(cohorts)
    kmax = max(cohorts)
    result = []
    k = kmin
    while k <= kmax:
        members = cohorts.get(k, [])
        entry_ret = []
        for j, N in enumerate(days):
            observed = 0
            retained = 0
            for pd in members:
                o, r = pd[j]
                if o:
                    observed += 1
                if r:
                    retained += 1
            rate = None if observed == 0 else (retained * 10000) // observed
            entry_ret.append({
                "day": N,
                "observed": observed,
                "retained": retained,
                "rate": rate,
            })
        result.append({
            "week": date.fromordinal(k).isoformat(),
            "users": len(members),
            "retention": entry_ret,
        })
        k += 7
    return result

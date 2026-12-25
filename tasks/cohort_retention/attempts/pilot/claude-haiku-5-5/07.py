from datetime import date, timedelta

_BASE = date(1970, 1, 1).toordinal()
_DAY = 86400


def _parse_offset(s):
    sign = -1 if s[0] == '-' else 1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return sign * (hh * 3600 + mm * 60)


def _parse_time(s):
    # YYYY-MM-DDTHH:MM:SS(+|-)HH:MM -> UTC seconds since epoch
    y = int(s[0:4]); mo = int(s[5:7]); d = int(s[8:10])
    H = int(s[11:13]); M = int(s[14:16]); S = int(s[17:19])
    off = _parse_offset(s[19:])
    days = date(y, mo, d).toordinal() - _BASE
    return days * _DAY + H * 3600 + M * 60 + S - off


def solve(data):
    obs = _parse_time(data["observed_until"])
    activity = set(data.get("activity_types", []))
    closing = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_offset = {}
    for u in data.get("users", []):
        user_offset[u["id"]] = _parse_offset(u["utc_offset"])

    events_by_user = {uid: [] for uid in user_offset}
    for e in data.get("events", []):
        uid = e["user"]
        if uid not in events_by_user:
            continue
        events_by_user[uid].append((_parse_time(e["at"]), e["type"]))

    # cohort ordinal (Sunday) -> list of (start, end, returns)
    cohorts = {}
    for uid, evs in events_by_user.items():
        end = obs
        for t, typ in evs:
            if typ in closing and t < end:
                end = t
        times = sorted(t for t, typ in evs if typ in activity and t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        # local calendar date in the user's offset
        local = start + user_offset[uid]
        local_day = local // _DAY
        d = date.fromordinal(local_day + _BASE)
        back = (d.weekday() + 1) % 7
        sunday = (d - timedelta(days=back)).toordinal()
        cohorts.setdefault(sunday, []).append((start, end, returns))

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    k = first
    while k <= last:
        members = cohorts.get(k, [])
        retention = []
        for N in days:
            observed = 0
            retained = 0
            for start, end, returns in members:
                if start + (N + 1) * _DAY <= end:
                    observed += 1
                    lo = start + N * _DAY
                    hi = start + (N + 1) * _DAY
                    if any(lo <= r < hi for r in returns):
                        retained += 1
            rate = (retained * 10000) // observed if observed > 0 else None
            retention.append({
                "day": N,
                "observed": observed,
                "retained": retained,
                "rate": rate,
            })
        week = date.fromordinal(k).isoformat()
        result.append({
            "week": week,
            "users": len(members),
            "retention": retention,
        })
        k += 7
    return result

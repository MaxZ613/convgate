from datetime import datetime, timedelta, timezone

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _parse_at(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> UTC epoch seconds
    main = s[:19]
    off = s[19:]
    dt = datetime(int(main[0:4]), int(main[5:7]), int(main[8:10]),
                  int(main[11:13]), int(main[14:16]), int(main[17:19]),
                  tzinfo=timezone.utc)
    u = int((dt - _EPOCH).total_seconds())
    return u - _parse_off(off)


def _parse_off(off):
    # "+HH:MM" / "-HH:MM" -> seconds
    sign = 1 if off[0] == '+' else -1
    return sign * (int(off[1:3]) * 3600 + int(off[4:6]) * 60)


def solve(data):
    obs = _parse_at(data["observed_until"])
    activity = set(data.get("activity_types", []))
    closing = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_off = {}
    for u in data.get("users", []):
        user_off[u["id"]] = _parse_off(u["utc_offset"])

    evs = {uid: [] for uid in user_off}
    closes = {uid: None for uid in user_off}
    for ev in data.get("events", []):
        uid = ev["user"]
        if uid not in user_off:
            continue
        t = _parse_at(ev["at"])
        typ = ev["type"]
        if typ in closing:
            if closes[uid] is None or t < closes[uid]:
                closes[uid] = t
        evs[uid].append((t, typ))

    records = []  # (sunday_date, start, end, returns)
    for uid in user_off:
        end = obs
        if closes[uid] is not None and closes[uid] < end:
            end = closes[uid]
        times = sorted(t for t, typ in evs[uid] if typ in activity and t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]
        local = start + user_off[uid]
        d = (_EPOCH + timedelta(seconds=local)).date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        records.append((sunday, start, end, returns))

    if not records:
        return []

    first = min(r[0] for r in records)
    last = max(r[0] for r in records)

    by_week = {}
    for rec in records:
        by_week.setdefault(rec[0], []).append(rec)

    result = []
    w = first
    while w <= last:
        members = by_week.get(w, [])
        retention = []
        for N in days:
            observed = 0
            retained = 0
            for _, start, end, returns in members:
                if start + 86400 * (N + 1) <= end:
                    observed += 1
                    lo = start + 86400 * N
                    hi = lo + 86400
                    if any(lo <= r < hi for r in returns):
                        retained += 1
            rate = (retained * 10000) // observed if observed > 0 else None
            retention.append({"day": N, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": w.isoformat(), "users": len(members),
                       "retention": retention})
        w = w + timedelta(days=7)

    return result

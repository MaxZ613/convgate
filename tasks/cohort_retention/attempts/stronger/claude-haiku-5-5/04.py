from datetime import datetime, timedelta, timezone, date


def _parse_off(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * (int(hh) * 60 + int(mm))


def _parse_ts(s):
    # returns aware UTC datetime
    body, off = s[:19], s[19:]
    naive = datetime.strptime(body, '%Y-%m-%dT%H:%M:%S')
    minutes = _parse_off(off)
    return (naive - timedelta(minutes=minutes)).replace(tzinfo=timezone.utc)


def _sunday_of(d):
    # d: date; Sunday-based week start
    # Python weekday(): Monday=0..Sunday=6
    delta = (d.weekday() + 1) % 7
    return d - timedelta(days=delta)


def solve(data):
    observed_until = _parse_ts(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))
    users = data.get("users", [])
    events = data.get("events", [])

    user_off = {}
    for u in users:
        user_off[u["id"]] = _parse_off(u["utc_offset"])

    by_user = {}
    for e in events:
        by_user.setdefault(e["user"], []).append(
            (_parse_ts(e["at"]), e["type"]))

    result_by_week = {}
    # per-user records: (week_sunday, start, end_of_obs, returns_sorted)
    records = []
    for u in users:
        uid = u["id"]
        evs = by_user.get(uid, [])
        # closing: earliest event with closing type
        end = observed_until
        closes = [t for t, ty in evs if ty in closing_types and t < end]
        if closes:
            end = min(closes)
        act = sorted(t for t, ty in evs
                     if ty in activity_types and t < end)
        if not act:
            continue
        start = act[0]
        returns = act[1:]
        # cohort week on user's local calendar
        local_start = start + timedelta(minutes=user_off[uid])
        week = _sunday_of(local_start.date())
        records.append((week, start, end, returns))

    if not records:
        return []

    first_week = min(r[0] for r in records)
    last_week = max(r[0] for r in records)

    counts = {}
    for week, start, end, returns in records:
        c = counts.setdefault(week, {
            "users": 0,
            "obs": [0] * len(days),
            "ret": [0] * len(days),
        })
        c["users"] += 1
        for i, N in enumerate(days):
            day_start = start + timedelta(hours=24 * N)
            day_end = day_start + timedelta(hours=24)
            if day_end > end:
                continue  # not observed
            c["obs"][i] += 1
            if any(day_start <= r < day_end for r in returns):
                c["ret"][i] += 1

    out = []
    w = first_week
    while w <= last_week:
        c = counts.get(w)
        ret_list = []
        for i, N in enumerate(days):
            if c is None:
                obs, ret = 0, 0
            else:
                obs, ret = c["obs"][i], c["ret"][i]
            rate = (ret * 10000) // obs if obs else None
            ret_list.append({"day": N, "observed": obs,
                             "retained": ret, "rate": rate})
        out.append({
            "week": w.isoformat(),
            "users": c["users"] if c else 0,
            "retention": ret_list,
        })
        w = w + timedelta(days=7)
    return out

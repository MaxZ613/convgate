from datetime import datetime, timedelta, timezone


def _parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def _parse_time(s):
    # "YYYY-MM-DDTHH:MM:SS" followed by +HH:MM / -HH:MM
    body = s[:-6]
    off = _parse_offset(s[-6:])
    naive = datetime.strptime(body, "%Y-%m-%dT%H:%M:%S")
    # UTC instant = local - offset
    return naive.replace(tzinfo=timezone.utc) - off


def solve(data):
    observed_until = _parse_time(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))
    users = data.get("users", [])
    events = data.get("events", [])

    user_offset = {}
    for u in users:
        user_offset[u["id"]] = _parse_offset(u["utc_offset"])

    by_user = {}
    for e in events:
        by_user.setdefault(e["user"], []).append(
            (_parse_time(e["at"]), e["type"])
        )

    one_day = timedelta(hours=24)

    # per-user info: (cohort_sunday_date, start, end_of_observation, return_times)
    user_infos = []
    for u in users:
        uid = u["id"]
        evs = by_user.get(uid, [])
        # closing time: earliest closing event
        closing_times = [t for t, typ in evs if typ in closing_types]
        end = observed_until
        if closing_times:
            c = min(closing_times)
            if c < end:
                end = c
        # activity events strictly before end
        acts = sorted(t for t, typ in evs if typ in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]
        off = user_offset[uid]
        local_start = (start + off).replace(tzinfo=None)
        # Sunday of the week: weekday() Mon=0..Sun=6; days back to Sunday
        days_back = (local_start.weekday() + 1) % 7
        sunday = (local_start - timedelta(days=days_back)).date()
        user_infos.append((sunday, start, end, returns))

    if not user_infos:
        return []

    first_sunday = min(info[0] for info in user_infos)
    last_sunday = max(info[0] for info in user_infos)

    # build all weeks
    weeks = []
    cur = first_sunday
    while cur <= last_sunday:
        weeks.append(cur)
        cur = cur + timedelta(days=7)

    week_index = {w: i for i, w in enumerate(weeks)}
    counts = [0] * len(weeks)
    obs = [[0] * len(days) for _ in weeks]
    ret = [[0] * len(days) for _ in weeks]

    for sunday, start, end, returns in user_infos:
        wi = week_index[sunday]
        counts[wi] += 1
        for di, n in enumerate(days):
            day_start = start + one_day * n
            day_end = day_start + one_day
            if day_end > end:
                continue
            obs[wi][di] += 1
            for r in returns:
                if day_start <= r < day_end:
                    ret[wi][di] += 1
                    break

    result = []
    for wi, w in enumerate(weeks):
        retention = []
        for di, n in enumerate(days):
            o = obs[wi][di]
            r = ret[wi][di]
            rate = (r * 10000) // o if o > 0 else None
            retention.append({"day": n, "observed": o, "retained": r, "rate": rate})
        result.append({
            "week": w.isoformat(),
            "users": counts[wi],
            "retention": retention,
        })
    return result

from datetime import datetime, timedelta, timezone


def _parse_ts(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware datetime (UTC-normalized by offset)
    body, sign, hh, mm = s[:-6], s[-6], s[-5:-3], s[-2:]
    off = timedelta(hours=int(hh), minutes=int(mm))
    if sign == "-":
        off = -off
    naive = datetime.strptime(body, "%Y-%m-%dT%H:%M:%S")
    return naive.replace(tzinfo=timezone(off))


def _parse_offset(s):
    sign = s[0]
    hh, mm = int(s[1:3]), int(s[4:6])
    off = timedelta(hours=hh, minutes=mm)
    return -off if sign == "-" else off


def solve(data):
    observed_until = _parse_ts(data["observed_until"])
    activity = set(data["activity_types"])
    closing = set(data["closing_types"])
    days = list(data["days"])

    users = {}
    for u in data["users"]:
        users[u["id"]] = {"off": _parse_offset(u["utc_offset"]), "events": []}

    for e in data["events"]:
        if e["user"] in users:
            users[e["user"]]["events"].append((_parse_ts(e["at"]), e["type"]))

    # per-user: observation end, start, returns
    cohort_data = {}  # week sunday date -> list of (start, end, returns list)
    for uid, info in users.items():
        evs = info["events"]
        # earliest closing event
        close_times = [t for t, ty in evs if ty in closing]
        end = observed_until
        if close_times:
            c = min(close_times)
            if c < end:
                end = c
        # activity events strictly before end
        acts = sorted(t for t, ty in evs if ty in activity and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]
        # cohort week: local calendar date in user's offset
        local_start = start.astimezone(timezone(info["off"]))
        d = local_start.date()
        # Sunday-based week: weekday() Monday=0..Sunday=6; days since Sunday = (weekday+1)%7
        since_sun = (d.weekday() + 1) % 7
        sunday = d - timedelta(days=since_sun)
        cohort_data.setdefault(sunday, []).append((start, end, returns))

    if not cohort_data:
        return []

    first = min(cohort_data)
    last = max(cohort_data)
    result = []
    week = first
    one_day = timedelta(hours=24)
    while week <= last:
        members = cohort_data.get(week, [])
        retention = []
        for N in days:
            observed = 0
            retained = 0
            for start, end, returns in members:
                day_begin = start + N * one_day
                day_end = day_begin + one_day
                if day_end <= end:
                    observed += 1
                    if any(day_begin <= r < day_end for r in returns):
                        retained += 1
            rate = (retained * 10000) // observed if observed > 0 else None
            retention.append({"day": N, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": week.isoformat(), "users": len(members),
                       "retention": retention})
        week = week + timedelta(days=7)
    return result

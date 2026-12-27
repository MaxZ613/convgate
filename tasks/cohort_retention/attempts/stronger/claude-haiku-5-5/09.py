from datetime import datetime, timedelta, timezone


def _parse_ts(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware datetime (UTC-based)
    body, sign, hh, mm = s[:-6], s[-6], s[-5:-3], s[-2:]
    naive = datetime.strptime(body, "%Y-%m-%dT%H:%M:%S")
    off = timedelta(hours=int(hh), minutes=int(mm))
    if sign == "-":
        off = -off
    return (naive - off).replace(tzinfo=timezone.utc)


def _parse_off(s):
    sign = s[0]
    hh = int(s[1:3])
    mm = int(s[4:6])
    off = timedelta(hours=hh, minutes=mm)
    return -off if sign == "-" else off


def solve(data):
    observed_until = _parse_ts(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_offsets = {}
    for u in data.get("users", []):
        user_offsets[u["id"]] = _parse_off(u["utc_offset"])

    events_by_user = {uid: [] for uid in user_offsets}
    for e in data.get("events", []):
        uid = e["user"]
        if uid not in events_by_user:
            continue
        events_by_user[uid].append((_parse_ts(e["at"]), e["type"]))

    # per-user computed info
    # cohort key -> list of per-user records
    cohorts = {}  # week_sunday(date) -> list of (end, start, returns)

    for uid, evs in events_by_user.items():
        # observation end: min(observed_until, earliest closing event)
        end = observed_until
        for t, typ in evs:
            if typ in closing_types and t < end:
                end = t
        # activity events strictly before end
        acts = sorted(t for t, typ in evs if typ in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]
        # cohort week in user's offset
        off = user_offsets[uid]
        local_start = start + off
        local_date = local_start.date()
        # weekday: Monday=0..Sunday=6; Sunday-based offset
        days_since_sunday = (local_date.weekday() + 1) % 7
        sunday = local_date - timedelta(days=days_since_sunday)
        cohorts.setdefault(sunday, []).append((end, start, returns))

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    cur = first
    while cur <= last:
        recs = cohorts.get(cur, [])
        ret_entries = []
        for d in days:
            observed = 0
            retained = 0
            for end, start, returns in recs:
                day_begin = start + timedelta(hours=24 * d)
                day_end = day_begin + timedelta(hours=24)
                if day_end <= end:
                    observed += 1
                    if any(day_begin <= r < day_end for r in returns):
                        retained += 1
            rate = (retained * 10000) // observed if observed else None
            ret_entries.append({
                "day": d,
                "observed": observed,
                "retained": retained,
                "rate": rate,
            })
        result.append({
            "week": cur.isoformat(),
            "users": len(recs),
            "retention": ret_entries,
        })
        cur = cur + timedelta(days=7)
    return result

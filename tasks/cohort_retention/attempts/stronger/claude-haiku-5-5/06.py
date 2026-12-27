from datetime import datetime, timedelta, timezone, date


def _parse_ts(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware datetime in UTC
    naive = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
    sign = 1 if s[19] == "+" else -1
    hh, mm = s[20:22], s[23:25]
    off = timedelta(hours=int(hh), minutes=int(mm)) * sign
    return (naive - off).replace(tzinfo=timezone.utc)


def _parse_offset(s):
    sign = 1 if s[0] == "+" else -1
    hh, mm = s[1:3], s[4:6]
    return timedelta(hours=int(hh), minutes=int(mm)) * sign


def solve(data):
    observed_until = _parse_ts(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))
    users = data.get("users", [])
    events = data.get("events", [])

    by_user = {}
    for ev in events:
        by_user.setdefault(ev["user"], []).append(
            (_parse_ts(ev["at"]), ev["type"])
        )

    # per-user record: (start, end_of_observation, list of activity times, offset)
    user_records = []
    for u in users:
        uid = u["id"]
        off = _parse_offset(u["utc_offset"])
        evs = by_user.get(uid, [])

        end = observed_until
        closing_times = [t for t, ty in evs if ty in closing_types and t < end]
        if closing_times:
            end = min(closing_times)

        acts = sorted(t for t, ty in evs if ty in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]
        user_records.append((start, end, acts, off))

    if not user_records:
        return []

    def week_sunday(start, off):
        local = (start + off).replace(tzinfo=None)
        d = local.date()
        # Monday=0..Sunday=6; days since last Sunday:
        since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=since_sunday)

    cohort_users = {}
    cohort_data = {}  # week -> list of (start, end, acts)
    for start, end, acts, off in user_records:
        wk = week_sunday(start, off)
        cohort_data.setdefault(wk, []).append((start, end, acts))

    first = min(cohort_data)
    last = max(cohort_data)
    result = []
    w = first
    one_week = timedelta(days=7)
    while w <= last:
        members = cohort_data.get(w, [])
        ret = []
        for N in days:
            observed = 0
            retained = 0
            for start, end, acts in members:
                day_start = start + timedelta(hours=24 * N)
                day_end = day_start + timedelta(hours=24)
                if day_end <= end:
                    observed += 1
                    # has a return (any activity beyond the start) in [day_start, day_end)
                    # the start itself is excluded from returns; it only matters for day 0
                    found = False
                    first_act_skipped = False
                    for t in acts:
                        if not first_act_skipped:
                            first_act_skipped = True
                            continue
                        if day_start <= t < day_end:
                            found = True
                            break
                    if found:
                        retained += 1
            rate = (retained * 10000) // observed if observed else None
            ret.append({"day": N, "observed": observed,
                        "retained": retained, "rate": rate})
        result.append({"week": w.isoformat(), "users": len(members),
                       "retention": ret})
        w += one_week
    return result

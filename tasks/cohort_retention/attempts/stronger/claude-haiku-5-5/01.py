from datetime import datetime, timedelta, timezone


def _parse_dt(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware datetime
    return datetime.fromisoformat(s)


def _parse_offset(s):
    sign = 1 if s[0] == "+" else -1
    hh, mm = s[1:].split(":")
    return timezone(sign * timedelta(hours=int(hh), minutes=int(mm)))


def solve(data):
    observed_until = _parse_dt(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))
    users = data.get("users", [])
    events = data.get("events", [])

    # Group events per user
    per_user = {u["id"]: [] for u in users}
    for ev in events:
        if ev["user"] in per_user:
            per_user[ev["user"]].append(ev)

    # Compute per-user info
    user_info = {}
    for u in users:
        uid = u["id"]
        tz_user = _parse_offset(u["utc_offset"])
        evs = per_user[uid]
        parsed = [(_parse_dt(e["at"]).astimezone(timezone.utc), e["type"]) for e in evs]

        # Closing: earliest closing-type event (UTC)
        end = observed_until.astimezone(timezone.utc)
        closing_times = [t for t, ty in parsed if ty in closing_types]
        if closing_times:
            c = min(closing_times)
            if c < end:
                end = c

        # Activity events strictly before end
        acts = sorted(t for t, ty in parsed if ty in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]  # every activity event except the start (ties handled by index)
        user_info[uid] = {
            "tz": tz_user,
            "start": start,
            "end": end,
            "returns": returns,
        }

    # Build cohort buckets
    def week_sunday(local_dt):
        # local_dt is aware in user's tz; date of Sunday starting the week
        d = local_dt.date()
        # Python weekday(): Monday=0 ... Sunday=6
        offset_to_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=offset_to_sunday)

    cohort_users = {}
    for uid, info in user_info.items():
        local_start = info["start"].astimezone(info["tz"])
        wk = week_sunday(local_start)
        cohort_users.setdefault(wk, []).append(uid)

    if not cohort_users:
        return []

    first = min(cohort_users)
    last = max(cohort_users)

    out = []
    wk = first
    while wk <= last:
        uids = cohort_users.get(wk, [])
        retention = []
        # Precompute per-user data for this cohort
        stats = {d: [0, 0] for d in days}  # [observed, retained]
        for uid in uids:
            info = user_info[uid]
            start = info["start"]
            end = info["end"]
            returns = info["returns"]
            for d in days:
                day_begin = start + timedelta(hours=24 * d)
                day_end = day_begin + timedelta(hours=24)
                if day_end <= end:
                    stats[d][0] += 1
                    if any(day_begin <= r < day_end for r in returns):
                        stats[d][1] += 1
        for d in days:
            obs, ret = stats[d]
            rate = (ret * 10000) // obs if obs > 0 else None
            retention.append({"day": d, "observed": obs, "retained": ret, "rate": rate})
        out.append({
            "week": wk.isoformat(),
            "users": len(uids),
            "retention": retention,
        })
        wk = wk + timedelta(days=7)
    return out

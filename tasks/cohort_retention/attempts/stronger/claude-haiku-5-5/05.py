from datetime import datetime, timedelta, timezone


def _parse_ts(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware datetime (UTC-based)
    base = s[:19]
    off = s[19:]
    dt = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
    sign = 1 if off[0] == "+" else -1
    hh = int(off[1:3])
    mm = int(off[4:6])
    delta = timedelta(hours=hh, minutes=mm) * sign
    return (dt - delta).replace(tzinfo=timezone.utc)


def _parse_offset(s):
    sign = 1 if s[0] == "+" else -1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return timedelta(hours=hh, minutes=mm) * sign


def _week_sunday(local_date):
    # local_date is a date; Sunday-start week
    # Python weekday(): Monday=0..Sunday=6; days since Sunday = (weekday+1)%7
    since_sunday = (local_date.weekday() + 1) % 7
    return local_date - timedelta(days=since_sunday)


def solve(data):
    observed_until = _parse_ts(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))
    users = data.get("users", [])
    events = data.get("events", [])

    user_offset = {}
    for u in users:
        user_offset[u["id"]] = _parse_offset(u["utc_offset"])

    # group events per user
    per_user = {u["id"]: [] for u in users}
    for e in events:
        uid = e["user"]
        if uid not in per_user:
            per_user[uid] = []
        per_user[uid].append((_parse_ts(e["at"]), e["type"]))

    # per-user computation
    cohorts = {}  # sunday date -> {"users": int, "obs": [int], "ret": [int]}
    nd = len(days)

    for uid, evs in per_user.items():
        if uid not in user_offset:
            continue
        # end of observation
        end = observed_until
        closing_times = [t for (t, ty) in evs if ty in closing_types]
        if closing_times:
            first_close = min(closing_times)
            if first_close < end:
                end = first_close
        # activity events strictly before end
        acts = sorted(t for (t, ty) in evs if ty in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]
        offset = user_offset[uid]
        local_start = (start + offset).date()
        week = _week_sunday(local_start)

        c = cohorts.get(week)
        if c is None:
            c = {"users": 0, "obs": [0] * nd, "ret": [0] * nd}
            cohorts[week] = c
        c["users"] += 1

        day_len = timedelta(hours=24)
        returns = acts[1:]
        for idx, n in enumerate(days):
            day_begin = start + day_len * n
            day_end = day_begin + day_len
            if day_end <= end:
                c["obs"][idx] += 1
                for r in returns:
                    if day_begin <= r < day_end:
                        c["ret"][idx] += 1
                        break

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    w = first
    while w <= last:
        c = cohorts.get(w)
        ret_list = []
        for idx, n in enumerate(days):
            if c is None:
                obs, retd = 0, 0
            else:
                obs, retd = c["obs"][idx], c["ret"][idx]
            rate = (retd * 10000) // obs if obs else None
            ret_list.append({"day": n, "observed": obs, "retained": retd, "rate": rate})
        result.append({
            "week": w.isoformat(),
            "users": c["users"] if c else 0,
            "retention": ret_list,
        })
        w = w + timedelta(days=7)
    return result

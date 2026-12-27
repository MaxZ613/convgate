from datetime import datetime, timedelta, timezone

def _parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * timedelta(hours=int(hh), minutes=int(mm))

def _parse_time(s):
    # s: YYYY-MM-DDTHH:MM:SS+HH:MM ; returns aware UTC datetime
    body = s[:19]
    off = _parse_offset(s[19:])
    dt = datetime.strptime(body, "%Y-%m-%dT%H:%M:%S")
    return (dt - off).replace(tzinfo=timezone.utc)

def solve(data):
    observed_until = _parse_time(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]

    # per-user event lists
    user_events = {u["id"]: [] for u in users}
    offsets = {u["id"]: _parse_offset(u["utc_offset"]) for u in users}
    for e in events:
        if e["user"] not in user_events:
            continue
        user_events[e["user"]].append((_parse_time(e["at"]), e["type"]))

    # cohort aggregation
    cohort_users = {}      # week_sunday(date) -> count
    cohort_obs = {}        # (week, idx) -> observed
    cohort_ret = {}        # (week, idx) -> retained

    for u in users:
        uid = u["id"]
        off = offsets[uid]
        evs = user_events[uid]

        # end of observation: earliest closing event, capped by observed_until
        end = observed_until
        for t, typ in evs:
            if typ in closing_types and t < end:
                end = t

        # activity events strictly before end
        acts = sorted(t for t, typ in evs if typ in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]

        # cohort: Sunday of the local date of start
        local = (start + off).replace(tzinfo=None)
        local_date = local.date()
        # weekday(): Monday=0..Sunday=6; days since Sunday = (weekday+1)%7
        since_sun = (local_date.weekday() + 1) % 7
        sunday = local_date - timedelta(days=since_sun)
        week = sunday.isoformat()
        cohort_users[week] = cohort_users.get(week, 0) + 1

        returns = acts[1:]
        for idx, N in enumerate(days):
            day_start = start + timedelta(hours=24 * N)
            day_end = day_start + timedelta(hours=24)
            key = (week, idx)
            if day_end <= end:
                cohort_obs[key] = cohort_obs.get(key, 0) + 1
                if any(day_start <= r < day_end for r in returns):
                    cohort_ret[key] = cohort_ret.get(key, 0) + 1

    if not cohort_users:
        return []

    first = min(datetime.fromisoformat(w).date() for w in cohort_users)
    last = max(datetime.fromisoformat(w).date() for w in cohort_users)

    result = []
    cur = first
    while cur <= last:
        week = cur.isoformat()
        retention = []
        for idx, N in enumerate(days):
            obs = cohort_obs.get((week, idx), 0)
            ret = cohort_ret.get((week, idx), 0)
            rate = (ret * 10000) // obs if obs > 0 else None
            retention.append({"day": N, "observed": obs,
                              "retained": ret, "rate": rate})
        result.append({"week": week,
                       "users": cohort_users.get(week, 0),
                       "retention": retention})
        cur += timedelta(days=7)
    return result

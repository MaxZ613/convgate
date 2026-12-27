from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    # find sign position for offset, after the date/time part (19 chars)
    main = s[:19]
    off = s[19:]
    sign = 1 if off[0] == '+' else -1
    oh = int(off[1:3])
    om = int(off[4:6])
    offset_minutes = sign * (oh * 60 + om)
    dt = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
    utc_dt = dt - timedelta(minutes=offset_minutes)
    return utc_dt.replace(tzinfo=timezone.utc), offset_minutes

def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    oh = int(s[1:3])
    om = int(s[4:6])
    return sign * (oh * 60 + om)

def solve(data):
    observed_until_utc, _ = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]

    users = data["users"]
    user_offset = {u["id"]: parse_offset(u["utc_offset"]) for u in users}

    events_by_user = {}
    for u in users:
        events_by_user[u["id"]] = []
    for e in data["events"]:
        uid = e["user"]
        at_utc, _ = parse_dt(e["at"])
        events_by_user[uid].append((at_utc, e["type"]))

    cohorts = {}  # week_sunday_date -> list of user records (for retention calc)

    for uid in user_offset:
        evs = events_by_user[uid]
        # end of observation
        end_obs = observed_until_utc
        closing_times = [t for t, typ in evs if typ in closing_types]
        if closing_times:
            earliest_closing = min(closing_times)
            if earliest_closing < end_obs:
                end_obs = earliest_closing

        # activity events before end_obs
        activity_events = [t for t, typ in evs if typ in activity_types and t < end_obs]
        if not activity_events:
            continue
        start = min(activity_events)
        returns = [t for t in activity_events if t != start]
        # Note: "if several share earliest time, one is start, others are not"
        # but others with same time as start that aren't "the" start become returns?
        # Re-read: "Every activity event except the start is a return."
        # So if multiple share earliest time, only one is start, rest are returns (even same time)
        # Let's recompute: count occurrences
        # We need to remove exactly one occurrence of the minimum time from the list to get returns
        returns = []
        removed_one = False
        for t in activity_events:
            if t == start and not removed_one:
                removed_one = True
                continue
            returns.append(t)

        off = user_offset[uid]
        # convert start to user's local time
        local_start = start + timedelta(minutes=off)
        # find the Sunday of that week (calendar week in local time, no tz needed now since local_start is naive-like)
        local_start_date = local_start.date()
        # weekday: Monday=0 ... Sunday=6; we want days since Sunday
        # Python: Monday=0,...,Sunday=6. Days since Sunday = (weekday+1)%7
        days_since_sunday = (local_start_date.weekday() + 1) % 7
        sunday = local_start_date - timedelta(days=days_since_sunday)

        cohorts.setdefault(sunday, []).append({
            "start": start,
            "returns": returns,
            "end_obs": end_obs,
        })

    if not cohorts:
        return []

    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())

    result = []
    week = min_week
    while week <= max_week:
        user_list = cohorts.get(week, [])
        n_users = len(user_list)
        retention = []
        for d in days:
            observed_count = 0
            retained_count = 0
            for rec in user_list:
                start = rec["start"]
                end_obs = rec["end_obs"]
                day_begin = start + timedelta(days=d)
                day_end = day_begin + timedelta(days=1)
                if day_end <= end_obs:
                    observed_count += 1
                    has_return = any(day_begin <= t < day_end for t in rec["returns"])
                    if has_return:
                        retained_count += 1
            if observed_count == 0:
                rate = None
            else:
                rate = (retained_count * 10000) // observed_count
            retention.append({
                "day": d,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        result.append({
            "week": week.strftime("%Y-%m-%d"),
            "users": n_users,
            "retention": retention
        })
        week = week + timedelta(days=7)

    return result

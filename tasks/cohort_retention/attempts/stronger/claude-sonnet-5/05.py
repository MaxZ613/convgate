from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    main = s[:19]
    off = s[19:]
    sign = 1 if off[0] == '+' else -1
    oh = int(off[1:3])
    om = int(off[4:6])
    offset = sign * (oh * 60 + om)
    dt = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
    utc = dt - timedelta(minutes=offset)
    return utc.replace(tzinfo=timezone.utc)

def parse_offset_minutes(s):
    sign = 1 if s[0] == '+' else -1
    oh = int(s[1:3])
    om = int(s[4:6])
    return sign * (oh * 60 + om)

def solve(data):
    observed_until = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]

    # group events by user
    events_by_user = {u["id"]: [] for u in users}
    for e in events:
        if e["user"] in events_by_user:
            events_by_user[e["user"]].append(e)

    user_offset = {u["id"]: parse_offset_minutes(u["utc_offset"]) for u in users}

    cohorts_data = {}  # week_sunday_str -> {"users":0, "per_day": {day: [observed, retained]}}

    for u in users:
        uid = u["id"]
        evs = events_by_user[uid]
        parsed = []
        for e in evs:
            t = parse_dt(e["at"])
            parsed.append((t, e["type"]))

        # end of observation
        end_obs = observed_until
        closing_times = [t for t, ty in parsed if ty in closing_types]
        if closing_times:
            earliest_closing = min(closing_times)
            if earliest_closing < end_obs:
                end_obs = earliest_closing

        # activity events that are not ignored (before end_obs) and type in activity_types
        activity_events = [t for t, ty in parsed if ty in activity_types and t < end_obs]

        if not activity_events:
            continue

        start = min(activity_events)
        returns = [t for t in activity_events if t != start]
        # careful: "if several share earliest time, one is start, others are not"
        # so only one event at the earliest time is removed as start, others at same time are returns
        # need to handle duplicates properly
        # find index of one occurrence of start time and remove it
        returns = []
        start_removed = False
        for t in activity_events:
            if not start_removed and t == start:
                start_removed = True
                continue
            returns.append(t)

        # cohort: calendar week in user's own offset
        off_min = user_offset[uid]
        local_start = start + timedelta(minutes=off_min)
        # find the Sunday of that week
        # local_start is a datetime (tz-aware utc but we treat its wall-clock as local)
        local_date = local_start.date()
        weekday = local_date.weekday()  # Monday=0 ... Sunday=6
        # convert to Sunday=0 ... Saturday=6 scheme
        days_since_sunday = (weekday + 1) % 7
        sunday_date = local_date - timedelta(days=days_since_sunday)
        week_key = sunday_date.isoformat()

        if week_key not in cohorts_data:
            cohorts_data[week_key] = {"users": 0, "per_day": {d: [0, 0] for d in days}}

        cohorts_data[week_key]["users"] += 1

        for d in days:
            day_start = start + timedelta(hours=24 * d)
            day_end = day_start + timedelta(hours=24)
            # observed on day N if whole of day N lies before end of observation
            # end_obs is inclusive boundary: day_end <= end_obs means observed
            if day_end <= end_obs:
                cohorts_data[week_key]["per_day"][d][0] += 1
                # retained if at least one return within [day_start, day_end)
                has_return = any(day_start <= t < day_end for t in returns)
                if has_return:
                    cohorts_data[week_key]["per_day"][d][1] += 1

    if not cohorts_data:
        return []

    # determine range of weeks
    all_weeks = sorted(cohorts_data.keys())
    first_week = datetime.strptime(all_weeks[0], "%Y-%m-%d").date()
    last_week = datetime.strptime(all_weeks[-1], "%Y-%m-%d").date()

    result = []
    cur = first_week
    while cur <= last_week:
        key = cur.isoformat()
        if key in cohorts_data:
            cd = cohorts_data[key]
            retention = []
            for d in days:
                obs, ret = cd["per_day"][d]
                if obs == 0:
                    rate = None
                else:
                    rate = (ret * 10000) // obs
                retention.append({"day": d, "observed": obs, "retained": ret, "rate": rate})
            result.append({"week": key, "users": cd["users"], "retention": retention})
        else:
            retention = [{"day": d, "observed": 0, "retained": 0, "rate": None} for d in days]
            result.append({"week": key, "users": 0, "retention": retention})
        cur = cur + timedelta(days=7)

    return result

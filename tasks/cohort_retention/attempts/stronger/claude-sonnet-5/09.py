from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    main = s[:19]
    off = s[19:]
    sign = 1 if off[0] == '+' else -1
    oh = int(off[1:3])
    om = int(off[4:6])
    offset_minutes = sign * (oh*60+om)
    dt = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
    utc_dt = dt - timedelta(minutes=offset_minutes)
    utc_dt = utc_dt.replace(tzinfo=timezone.utc)
    return utc_dt

def parse_offset_minutes(s):
    sign = 1 if s[0] == '+' else -1
    oh = int(s[1:3])
    om = int(s[3:5])
    return sign*(oh*60+om)

def solve(data):
    observed_until = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]

    events_by_user = {}
    for u in users:
        events_by_user[u["id"]] = []
    for e in events:
        if e["user"] in events_by_user:
            events_by_user[e["user"]].append(e)

    cohorts = {}  # week_sunday_date -> list of per-user retention data

    for u in users:
        uid = u["id"]
        offset_min = parse_offset_minutes(u["utc_offset"])
        user_events = events_by_user[uid]

        # parse all events times
        parsed = []
        for e in user_events:
            t = parse_dt(e["at"])
            parsed.append((t, e["type"]))

        # determine end of observation
        end_obs = observed_until
        closing_times = [t for (t, typ) in parsed if typ in closing_types]
        if closing_times:
            earliest_closing = min(closing_times)
            if earliest_closing < end_obs:
                end_obs = earliest_closing

        # activity events: not ignored (strictly before end_obs) and type in activity_types
        activity_events = [t for (t, typ) in parsed if typ in activity_types and t < end_obs]

        if not activity_events:
            continue  # no cohort

        start = min(activity_events)
        returns = [t for t in activity_events if t > start]
        # Note: if several share earliest time, only one is start, rest at that exact time are returns
        # count of events exactly equal to start minus one should be returns too
        # Let's recompute properly: find all events, one instance is start, others (even at same time) are returns
        count_at_start_time = sum(1 for t in activity_events if t == start)
        # among activity_events, total count = len(activity_events)
        # returns = all except the one designated as start
        num_returns_total_events = len(activity_events) - 1
        # returns list for timing purposes: all activity_events except one instance at `start` time
        # build returns list by removing one occurrence of start time
        returns = list(activity_events)
        returns.remove(start)  # removes one instance with value == start

        # cohort: calendar week of start, in user's own offset
        local_start = start + timedelta(minutes=offset_min)
        # find Sunday of that week
        # weekday(): Monday=0 ... Sunday=6
        local_date = local_start.date()
        days_since_sunday = (local_date.weekday() + 1) % 7  # Monday=0->1, Sunday=6->0
        sunday_date = local_date - timedelta(days=days_since_sunday)

        # compute end_obs in UTC, start in UTC - used directly for day boundaries since
        # day N boundaries are defined purely by elapsed time from start (24h periods), timezone-independent
        day_results = []
        for n in days:
            day_start = start + timedelta(days=n)
            day_end = day_start + timedelta(days=1)
            observed_flag = day_end <= end_obs
            retained_flag = False
            if observed_flag:
                for rt in returns:
                    if day_start <= rt < day_end:
                        retained_flag = True
                        break
            day_results.append((observed_flag, retained_flag))

        cohorts.setdefault(sunday_date, []).append(day_results)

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
        for i, d in enumerate(days):
            observed_count = 0
            retained_count = 0
            for user_days in user_list:
                obs_flag, ret_flag = user_days[i]
                if obs_flag:
                    observed_count += 1
                    if ret_flag:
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

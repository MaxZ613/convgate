from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    # offset is always 6 chars at the end: sign HH:MM
    sign = s[-6]
    assert sign in '+-'
    offset_str = s[-5:]
    base = s[:-6]
    oh, om = offset_str.split(':')
    oh = int(oh)
    om = int(om)
    total_minutes = oh*60+om
    if sign == '-':
        total_minutes = -total_minutes
    dt_naive = datetime.strptime(base, "%Y-%m-%dT%H:%M:%S")
    utc_dt = dt_naive - timedelta(minutes=total_minutes)
    return utc_dt.replace(tzinfo=timezone.utc)

def parse_offset_minutes(s):
    sign = s[0]
    oh, om = s[1:].split(':')
    total = int(oh)*60+int(om)
    if sign == '-':
        total = -total
    return total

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

    cohorts = {}  # week_date (date) -> list of user results

    for u in users:
        uid = u["id"]
        offset_min = parse_offset_minutes(u["utc_offset"])
        user_events = events_by_user[uid]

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

        # events not ignored: before end_obs (strictly before, since events at end or after are ignored)
        valid_events = [(t, typ) for (t, typ) in parsed if t < end_obs]

        activity_events = [(t, typ) for (t, typ) in valid_events if typ in activity_types]

        if not activity_events:
            continue  # no cohort

        start_time = min(t for t, typ in activity_events)

        # returns: activity events except the start (only one instance of start is excluded)
        # find all activity events with time == start_time, exclude exactly one (the start)
        # but counting: "every activity event except the start is a return"
        # So among events at start_time, only one is "the start", rest are returns.
        # We need to pick one to exclude. Since they're indistinguishable in terms of counting,
        # we just need count of returns = total activity events - 1 (removing one instance at start_time)
        
        # Build list of return times: all activity event times except one occurrence of start_time
        times_list = [t for t, typ in activity_events]
        times_list.sort()
        # remove first occurrence of start_time (which is the earliest, so it's times_list[0])
        return_times = times_list[1:]  # since sorted, the first one is the start instant removed

        # cohort week: calendar week in user's own offset, based on start_time
        # convert start_time (UTC) to user's local time
        local_start = start_time + timedelta(minutes=offset_min)
        # local_start is a naive-like datetime but still has tzinfo utc; just use its date/time fields
        # local_start.weekday(): Monday=0 ... Sunday=6
        # we want the Sunday of that week
        local_date = local_start.date()
        # Python: Monday=0, Sunday=6
        wd = local_date.weekday()  # Monday=0..Sunday=6
        days_since_sunday = (wd + 1) % 7  # Sunday->0, Monday->1, ..., Saturday->6
        sunday_date = local_date - timedelta(days=days_since_sunday)

        # for each day N in days, compute observed and retained
        day_results = []
        for n in days:
            day_start = start_time + timedelta(hours=24*n)
            day_end = day_start + timedelta(hours=24)
            observed_flag = day_end <= end_obs
            retained_flag = False
            if observed_flag:
                for rt in return_times:
                    if day_start <= rt < day_end:
                        retained_flag = True
                        break
            day_results.append((observed_flag, retained_flag))

        if sunday_date not in cohorts:
            cohorts[sunday_date] = []
        cohorts[sunday_date].append(day_results)

    if not cohorts:
        return []

    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())

    result = []
    cur = min_week
    while cur <= max_week:
        user_list = cohorts.get(cur, [])
        n_users = len(user_list)
        retention = []
        for idx, n in enumerate(days):
            observed_count = 0
            retained_count = 0
            for dr in user_list:
                obs_flag, ret_flag = dr[idx]
                if obs_flag:
                    observed_count += 1
                    if ret_flag:
                        retained_count += 1
            if observed_count == 0:
                rate = None
            else:
                rate = (retained_count * 10000) // observed_count
            retention.append({
                "day": n,
                "observed": observed_count,
                "retained": retained_count,
                "rate": rate
            })
        result.append({
            "week": cur.isoformat(),
            "users": n_users,
            "retention": retention
        })
        cur = cur + timedelta(days=7)

    return result

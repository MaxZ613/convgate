from datetime import datetime, timedelta, date, timezone


def parse_time(s):
    # Format: YYYY-MM-DDTHH:MM:SS followed by +HH:MM or -HH:MM
    sign = s[-6]
    assert sign in '+-'
    offset_str = s[-5:]
    dt_str = s[:-6]
    oh, om = offset_str.split(':')
    offset_minutes = int(oh) * 60 + int(om)
    if sign == '-':
        offset_minutes = -offset_minutes
    naive = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
    utc_dt = naive - timedelta(minutes=offset_minutes)
    return utc_dt.replace(tzinfo=timezone.utc)


def parse_offset(s):
    sign = s[0]
    oh, om = s[1:].split(':')
    offset_minutes = int(oh) * 60 + int(om)
    if sign == '-':
        offset_minutes = -offset_minutes
    return offset_minutes


def solve(data):
    observed_until = parse_time(data["observed_until"])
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

    cohorts = {}  # week_date -> list of users (their retention data)

    for u in users:
        uid = u["id"]
        offset_minutes = parse_offset(u["utc_offset"])
        user_events = events_by_user[uid]

        # determine end of observation
        end_of_obs = observed_until
        earliest_closing = None
        for e in user_events:
            if e["type"] in closing_types:
                t = parse_time(e["at"])
                if earliest_closing is None or t < earliest_closing:
                    earliest_closing = t
        if earliest_closing is not None and earliest_closing < end_of_obs:
            end_of_obs = earliest_closing

        # activity events that are not ignored (strictly before end_of_obs)
        activity_events = []
        for e in user_events:
            if e["type"] in activity_types:
                t = parse_time(e["at"])
                if t < end_of_obs:
                    activity_events.append(t)

        if not activity_events:
            continue

        start = min(activity_events)
        returns = [t for t in activity_events if t > start]

        # cohort: calendar week of start in user's own offset
        local_start = start + timedelta(minutes=offset_minutes)
        local_date = local_start.date()
        # find Sunday of that week; Python weekday(): Monday=0..Sunday=6
        # we want the Sunday that starts the week containing local_date
        days_since_sunday = (local_date.weekday() + 1) % 7  # Sunday->0, Monday->1, ..., Saturday->6
        sunday = local_date - timedelta(days=days_since_sunday)

        # compute per-day observed/retained
        day_results = []
        for n in days:
            day_start = start + timedelta(hours=24 * n)
            day_end = day_start + timedelta(hours=24)
            observed = day_end <= end_of_obs
            retained = False
            if observed:
                for t in returns:
                    if day_start <= t < day_end:
                        retained = True
                        break
            day_results.append((observed, retained))

        cohorts.setdefault(sunday, []).append(day_results)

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
        for idx, n in enumerate(days):
            observed_count = 0
            retained_count = 0
            for ur in user_list:
                obs, ret = ur[idx]
                if obs:
                    observed_count += 1
                    if ret:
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
            "week": week.strftime("%Y-%m-%d"),
            "users": n_users,
            "retention": retention
        })
        week = week + timedelta(days=7)

    return result

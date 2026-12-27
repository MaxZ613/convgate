from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    # find the sign position for offset, searching from position 19 (after seconds)
    body = s[:19]
    off = s[19:]
    sign = 1 if off[0] == '+' else -1
    oh = int(off[1:3])
    om = int(off[4:6])
    offset_minutes = sign * (oh * 60 + om)
    naive = datetime.strptime(body, "%Y-%m-%dT%H:%M:%S")
    utc_dt = naive - timedelta(minutes=offset_minutes)
    return utc_dt.replace(tzinfo=timezone.utc), offset_minutes

def solve(data):
    observed_until, _ = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]

    user_offset = {}
    for u in users:
        off = u["utc_offset"]
        sign = 1 if off[0] == '+' else -1
        oh = int(off[1:3])
        om = int(off[4:6])
        user_offset[u["id"]] = sign * (oh*60+om)

    events_by_user = {u["id"]: [] for u in users}
    for e in events:
        uid = e["user"]
        if uid not in events_by_user:
            continue
        dt, _ = parse_dt(e["at"])
        events_by_user[uid].append((dt, e["type"]))

    cohorts = {}  # week_start_date(sunday) -> list of user results

    for u in users:
        uid = u["id"]
        offm = user_offset[uid]
        evs = events_by_user[uid]
        evs.sort(key=lambda x: x[0])

        # end of observation
        end_obs = observed_until
        for dt, typ in evs:
            if typ in closing_types:
                if dt < end_obs:
                    end_obs = dt
                break  # earliest closing event only matters, but need earliest overall
        # actually need earliest closing event time, not just first in sorted order by time - but evs sorted by time so first closing event found is earliest
        # redo properly: find min over closing events
        closing_times = [dt for dt, typ in evs if typ in closing_types]
        if closing_times:
            earliest_closing = min(closing_times)
            if earliest_closing < observed_until:
                end_obs = earliest_closing
            else:
                end_obs = observed_until
        else:
            end_obs = observed_until

        # activity events before end_obs (ignored at or after end_obs)
        activity_events = [dt for dt, typ in evs if typ in activity_types and dt < end_obs]

        if not activity_events:
            continue  # no cohort

        start = min(activity_events)
        returns = [dt for dt in activity_events if dt != start]
        # but if multiple share earliest time, only one is start, rest are returns
        # count: number of activity events equal to start minus 1 are returns too
        # Let's redo: start is one event with time == start_time. All other activity events (including those with same time) are returns.
        count_at_start = sum(1 for dt in activity_events if dt == start)
        returns = []
        used_start = False
        for dt in activity_events:
            if dt == start and not used_start:
                used_start = True
                continue
            returns.append(dt)

        # cohort week: calendar week in user's own offset, based on start time
        start_local = start + timedelta(minutes=offm)
        # find Sunday of that week
        local_date = start_local.date()
        # weekday: Monday=0 ... Sunday=6 in Python's date.weekday()
        # we want days since last Sunday
        dow = local_date.weekday()  # Mon=0,...,Sun=6
        days_since_sunday = (dow + 1) % 7
        sunday_date = local_date - timedelta(days=days_since_sunday)

        # for each day N in days, determine observed/retained
        per_day = {}
        for n in days:
            day_start = start + timedelta(hours=24*n)
            day_end = day_start + timedelta(hours=24)
            observed_flag = day_end <= end_obs
            retained_flag = False
            if observed_flag:
                for r in returns:
                    if day_start <= r < day_end:
                        retained_flag = True
                        break
            per_day[n] = (observed_flag, retained_flag)

        cohorts.setdefault(sunday_date, []).append(per_day)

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
        for n in days:
            observed_count = 0
            retained_count = 0
            for per_day in user_list:
                obs_flag, ret_flag = per_day[n]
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

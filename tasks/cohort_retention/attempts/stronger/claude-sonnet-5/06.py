def solve(data):
    from datetime import datetime, timedelta, timezone, date

    def parse_dt(s):
        # format YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
        # split off offset
        sign_pos = None
        for i in range(len(s) - 1, -1, -1):
            if s[i] in '+-':
                sign_pos = i
                break
        main = s[:sign_pos]
        off = s[sign_pos:]
        dt = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
        sign = 1 if off[0] == '+' else -1
        oh, om = off[1:].split(':')
        offset = timedelta(hours=int(oh), minutes=int(om)) * sign
        utc_dt = dt - offset
        return utc_dt

    def parse_offset(s):
        sign = 1 if s[0] == '+' else -1
        oh, om = s[1:].split(':')
        return timedelta(hours=int(oh), minutes=int(om)) * sign

    observed_until = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]

    user_offsets = {}
    for u in data["users"]:
        user_offsets[u["id"]] = parse_offset(u["utc_offset"])

    events_by_user = {u["id"]: [] for u in data["users"]}
    for e in data["events"]:
        uid = e["user"]
        if uid not in events_by_user:
            continue
        t = parse_dt(e["at"])
        events_by_user[uid].append((t, e["type"]))

    cohorts = {}  # week_date -> {"users": int, counts per day: [observed, retained]}

    for uid, uoff in user_offsets.items():
        evs = events_by_user[uid]
        evs.sort(key=lambda x: x[0])

        # end of observation
        end_obs = observed_until
        for t, typ in evs:
            if typ in closing_types:
                if t < end_obs:
                    end_obs = t
                break  # earliest closing event since sorted, first match is earliest closing
        # actually need earliest closing event among all events, not just first encountered
        closing_times = [t for t, typ in evs if typ in closing_types]
        if closing_times:
            earliest_closing = min(closing_times)
            if earliest_closing < observed_until:
                end_obs = earliest_closing
            else:
                end_obs = observed_until
        else:
            end_obs = observed_until

        # activity events before end_obs (strictly before, ignored at or after)
        activity_evs = [t for t, typ in evs if typ in activity_types and t < end_obs]
        if not activity_evs:
            continue  # no cohort

        start = min(activity_evs)
        returns = [t for t in activity_evs if t > start]
        # Note: ties at earliest time - only one is start, others are returns.
        # Since multiple could equal start time, count = len(activity_evs) - 1 instances of start time total but only one excluded
        # Need to handle: returns = all activity events except exactly one instance of the minimum time
        min_time = start
        count_min = activity_evs.count(min_time)
        if count_min > 1:
            # all but one copy of min_time are returns too
            returns = []
            removed_one = False
            for t in activity_evs:
                if t == min_time and not removed_one:
                    removed_one = True
                    continue
                returns.append(t)
        else:
            returns = [t for t in activity_evs if t != min_time]

        # cohort week: calendar week in user's own offset, based on start time
        local_start = start + uoff
        # find Sunday of that week
        # local_start is a naive datetime representing local time
        local_date = local_start.date()
        weekday = (local_date.weekday() + 1) % 7  # Monday=0..Sunday=6 -> want Sunday=0
        # Python weekday(): Monday=0,...,Sunday=6
        # We want days since Sunday: Sunday->0, Monday->1,...Saturday->6
        days_since_sunday = (local_date.weekday() + 1) % 7
        sunday = local_date - timedelta(days=days_since_sunday)

        if sunday not in cohorts:
            cohorts[sunday] = {
                "users": 0,
                "observed": [0] * len(days),
                "retained": [0] * len(days),
            }
        cohorts[sunday]["users"] += 1

        for idx, n in enumerate(days):
            day_start = start + timedelta(hours=24 * n)
            day_end = day_start + timedelta(hours=24)
            # observed if day_end <= end_obs
            if day_end <= end_obs:
                cohorts[sunday]["observed"][idx] += 1
                # retained if has at least one return in [day_start, day_end)
                has_return = any(day_start <= t < day_end for t in returns)
                if has_return:
                    cohorts[sunday]["retained"][idx] += 1

    if not cohorts:
        return []

    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())

    result = []
    cur = min_week
    while cur <= max_week:
        if cur in cohorts:
            c = cohorts[cur]
            retention = []
            for idx, n in enumerate(days):
                obs = c["observed"][idx]
                ret = c["retained"][idx]
                if obs == 0:
                    rate = None
                else:
                    rate = (ret * 10000) // obs
                retention.append({"day": n, "observed": obs, "retained": ret, "rate": rate})
            result.append({
                "week": cur.isoformat(),
                "users": c["users"],
                "retention": retention,
            })
        else:
            retention = []
            for n in days:
                retention.append({"day": n, "observed": 0, "retained": 0, "rate": None})
            result.append({
                "week": cur.isoformat(),
                "users": 0,
                "retention": retention,
            })
        cur = cur + timedelta(days=7)

    return result

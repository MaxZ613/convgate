def solve(data):
    from datetime import datetime, timedelta, timezone

    def parse_dt(s):
        # format YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
        sign = 1 if '+' in s[19:] else -1
        # find the offset part: last 6 chars are +HH:MM or -HH:MM
        main = s[:19]
        off = s[19:]
        sign = 1 if off[0] == '+' else -1
        oh = int(off[1:3])
        om = int(off[4:6])
        offset_minutes = sign * (oh*60+om)
        dt_naive = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
        utc = dt_naive - timedelta(minutes=offset_minutes)
        return utc

    def parse_offset(s):
        sign = 1 if s[0] == '+' else -1
        oh = int(s[1:3])
        om = int(s[4:6])
        return sign * (oh*60+om)

    observed_until = parse_dt(data["observed_until"])
    activity_types = set(data["activity_types"])
    closing_types = set(data["closing_types"])
    days = data["days"]
    users = data["users"]
    events = data["events"]

    # group events by user
    events_by_user = {}
    for e in events:
        events_by_user.setdefault(e["user"], []).append(e)

    cohorts = {}  # week_sunday_date -> {"users": int, per day: {"observed":0,"retained":0}}

    user_offset = {u["id"]: parse_offset(u["utc_offset"]) for u in users}

    for u in users:
        uid = u["id"]
        off_min = user_offset[uid]
        evs = events_by_user.get(uid, [])

        # parse all events with utc time
        parsed = []
        for e in evs:
            utc_t = parse_dt(e["at"])
            parsed.append((utc_t, e["type"]))

        # end of observation
        end_obs = observed_until
        for utc_t, typ in parsed:
            if typ in closing_types:
                if utc_t < end_obs:
                    end_obs = utc_t

        # activity events before end_obs (ignored if >= end_obs)
        activity_events = [utc_t for utc_t, typ in parsed if typ in activity_types and utc_t < end_obs]

        if not activity_events:
            continue

        start = min(activity_events)
        returns = sorted(t for t in activity_events if t != start)
        # note: there could be duplicates equal to start that are "not the start" - only one is start
        # count how many equal to start, rest are returns
        count_at_start = sum(1 for t in activity_events if t == start)
        # one of them is start, rest (count_at_start - 1) are returns at same time as start
        extra_returns_at_start = count_at_start - 1
        returns_times = [t for t in activity_events if t == start][1:]  # these count as returns
        returns_times += [t for t in activity_events if t > start]

        # determine cohort week: calendar week in user's own offset, based on start time
        # convert start (utc) to local time using user's offset
        local_start = start + timedelta(minutes=off_min)
        # local_start is a naive datetime representing local wall clock time
        local_date = local_start.date()
        # find Sunday of that week: weekday() Monday=0..Sunday=6
        # we want the Sunday that is <= local_date, with weeks Sun-Sat
        # Python's weekday(): Monday=0,...,Sunday=6
        wd = local_date.weekday()  # Monday=0..Sunday=6
        # days since last Sunday: if Sunday, wd=6, since_sunday=0
        since_sunday = (wd + 1) % 7
        sunday_date = local_date - timedelta(days=since_sunday)

        if sunday_date not in cohorts:
            cohorts[sunday_date] = {"users": 0, "retention": {d: {"observed":0,"retained":0} for d in days}}
        cohorts[sunday_date]["users"] += 1

        # for each day N, determine day window in utc: [start + N*24h, start + (N+1)*24h)
        for d in days:
            day_start = start + timedelta(days=d)
            day_end = start + timedelta(days=d+1)
            # observed if day_end <= end_obs
            if day_end <= end_obs:
                cohorts[sunday_date]["retention"][d]["observed"] += 1
                # retained if has at least one return in [day_start, day_end)
                has_return = any(day_start <= rt < day_end for rt in returns_times)
                if has_return:
                    cohorts[sunday_date]["retention"][d]["retained"] += 1

    if not cohorts:
        return []

    min_week = min(cohorts.keys())
    max_week = max(cohorts.keys())

    result = []
    cur = min_week
    while cur <= max_week:
        if cur in cohorts:
            c = cohorts[cur]
            retention_list = []
            for d in days:
                obs = c["retention"][d]["observed"]
                ret = c["retention"][d]["retained"]
                if obs == 0:
                    rate = None
                else:
                    rate = (ret * 10000) // obs
                retention_list.append({"day": d, "observed": obs, "retained": ret, "rate": rate})
            result.append({"week": cur.strftime("%Y-%m-%d"), "users": c["users"], "retention": retention_list})
        else:
            retention_list = [{"day": d, "observed": 0, "retained": 0, "rate": None} for d in days]
            result.append({"week": cur.strftime("%Y-%m-%d"), "users": 0, "retention": retention_list})
        cur = cur + timedelta(days=7)

    return result

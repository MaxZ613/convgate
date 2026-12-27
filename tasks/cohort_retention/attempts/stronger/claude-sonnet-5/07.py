from datetime import datetime, timedelta, timezone

def parse_dt(s):
    # format: YYYY-MM-DDTHH:MM:SS+HH:MM or -HH:MM
    main = s[:19]
    off = s[19:]
    sign = 1 if off[0] == '+' else -1
    oh = int(off[1:3])
    om = int(off[4:6])
    offset = timedelta(hours=oh, minutes=om) * sign
    naive = datetime.strptime(main, "%Y-%m-%dT%H:%M:%S")
    utc_time = naive - offset
    return utc_time.replace(tzinfo=timezone.utc)

def parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    oh = int(s[1:3])
    om = int(s[3:5] if s[3] != ':' else s[4:6])
    # handle colon format +HH:MM
    oh = int(s[1:3])
    om = int(s[4:6])
    return timedelta(hours=oh, minutes=om) * sign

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

    cohorts = {}  # week_date -> {"users": int, "retention": [[observed, retained] per day]}

    for u in users:
        uid = u["id"]
        offset = parse_offset(u["utc_offset"])
        evs = events_by_user[uid]
        
        # determine end of observation
        end = observed_until
        for e in evs:
            if e["type"] in closing_types:
                t = parse_dt(e["at"])
                if t < end:
                    end = t
        
        # activity events before end (ignored if at or after end)
        activity_evs = []
        for e in evs:
            if e["type"] in activity_types:
                t = parse_dt(e["at"])
                if t < end:
                    activity_evs.append(t)
        
        if not activity_evs:
            continue
        
        start = min(activity_evs)
        returns = [t for t in activity_evs if t > start]
        
        # cohort: calendar week of start in user's own offset
        local_start = start + offset
        # find the Sunday of that week
        # local_start is a naive-like datetime but has tzinfo utc; treat as wall clock
        local_date = local_start.date()
        # weekday(): Monday=0 ... Sunday=6
        # we want days since last Sunday
        days_since_sunday = (local_date.weekday() + 1) % 7
        sunday_date = local_date - timedelta(days=days_since_sunday)
        
        week_key = sunday_date
        
        if week_key not in cohorts:
            cohorts[week_key] = {
                "users": 0,
                "retention": [[0, 0] for _ in days]
            }
        
        cohorts[week_key]["users"] += 1
        
        # for each day N, compute day window in absolute UTC time
        for idx, n in enumerate(days):
            day_start = start + timedelta(hours=24*n)
            day_end = day_start + timedelta(hours=24)
            # observed on day N if day_end <= end (whole day before end of observation)
            if day_end <= end:
                cohorts[week_key]["retention"][idx][0] += 1
                # retained if has return in [day_start, day_end)
                has_return = any(day_start <= r < day_end for r in returns)
                if has_return:
                    cohorts[week_key]["retention"][idx][1] += 1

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
                observed, retained = c["retention"][idx]
                if observed == 0:
                    rate = None
                else:
                    rate = (retained * 10000) // observed
                retention.append({
                    "day": n,
                    "observed": observed,
                    "retained": retained,
                    "rate": rate
                })
            result.append({
                "week": cur.strftime("%Y-%m-%d"),
                "users": c["users"],
                "retention": retention
            })
        else:
            retention = []
            for n in days:
                retention.append({
                    "day": n,
                    "observed": 0,
                    "retained": 0,
                    "rate": None
                })
            result.append({
                "week": cur.strftime("%Y-%m-%d"),
                "users": 0,
                "retention": retention
            })
        cur += timedelta(days=7)

    return result

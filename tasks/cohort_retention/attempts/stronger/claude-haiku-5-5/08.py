from datetime import datetime, timedelta, timezone, date


def _parse_offset(s):
    sign = 1 if s[0] == '+' else -1
    hh, mm = s[1:].split(':')
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def _parse_time(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware UTC datetime
    body, off = s[:19], s[19:]
    naive = datetime.strptime(body, "%Y-%m-%dT%H:%M:%S")
    return naive.replace(tzinfo=timezone.utc) - _parse_offset(off)


def solve(data):
    observed_until = _parse_time(data["observed_until"])
    activity_types = set(data.get("activity_types", []))
    closing_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))
    users = data.get("users", [])
    events = data.get("events", [])

    offsets = {u["id"]: _parse_offset(u["utc_offset"]) for u in users}

    # Group events per user as (utc_time, type)
    per_user = {}
    for e in events:
        per_user.setdefault(e["user"], []).append((_parse_time(e["at"]), e["type"]))

    # cohort_key -> list of per-user records
    cohorts = {}

    for uid, evs in per_user.items():
        if uid not in offsets:
            continue
        # Earliest closing event
        end = observed_until
        closing_times = [t for t, ty in evs if ty in closing_types]
        if closing_times:
            c = min(closing_times)
            if c < end:
                end = c
        # Activity events strictly before end
        acts = sorted(t for t, ty in evs if ty in activity_types and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]

        # Cohort: Sunday of the local date containing start
        local = (start + offsets[uid]).replace(tzinfo=None)
        local_date = local.date()
        # Python weekday: Monday=0..Sunday=6; days since Sunday:
        since_sun = (local_date.weekday() + 1) % 7
        sunday = local_date - timedelta(days=since_sun)

        # Precompute for each day N: observed flag and retained flag
        rec = []
        for n in days:
            day_start = start + timedelta(hours=24 * n)
            day_end = day_start + timedelta(hours=24)
            observed = day_end <= end
            retained = observed and any(day_start <= r < day_end for r in returns)
            rec.append((observed, retained))
        cohorts.setdefault(sunday, []).append(rec)

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    cur = first
    while cur <= last:
        members = cohorts.get(cur, [])
        retention = []
        for i, n in enumerate(days):
            observed = sum(1 for m in members if m[i][0])
            retained = sum(1 for m in members if m[i][1])
            rate = (retained * 10000) // observed if observed else None
            retention.append({"day": n, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": cur.isoformat(), "users": len(members),
                       "retention": retention})
        cur = cur + timedelta(days=7)
    return result

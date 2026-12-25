from datetime import datetime, timedelta, date


def _parse_time(s):
    dt = datetime.fromisoformat(s)
    return int(round(dt.timestamp()))


def _parse_offset(s):
    sign = -1 if s[0] == '-' else 1
    h = int(s[1:3])
    m = int(s[4:6])
    return sign * (h * 3600 + m * 60)


def solve(data):
    obs = _parse_time(data["observed_until"])
    activity = set(data.get("activity_types", []))
    closing = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    offsets = {}
    for u in data.get("users", []):
        offsets[u["id"]] = _parse_offset(u["utc_offset"])

    events_by_user = {uid: [] for uid in offsets}
    for ev in data.get("events", []):
        uid = ev["user"]
        if uid not in events_by_user:
            continue
        events_by_user[uid].append((_parse_time(ev["at"]), ev["type"]))

    epoch = datetime(1970, 1, 1)
    cohort_counts = {}      # sunday date -> number of users
    # per cohort: list of per-day [observed, retained]
    cohort_stats = {}
    DAY = 86400

    for uid, evs in events_by_user.items():
        closes = [t for t, typ in evs if typ in closing]
        end = obs
        if closes:
            end = min(end, min(closes))
        acts = sorted(t for t, typ in evs if typ in activity and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]

        off = offsets[uid]
        local = epoch + timedelta(seconds=start + off)
        d = local.date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)

        if sunday not in cohort_counts:
            cohort_counts[sunday] = 0
            cohort_stats[sunday] = [[0, 0] for _ in days]
        cohort_counts[sunday] += 1
        stats = cohort_stats[sunday]

        for i, n in enumerate(days):
            w_start = start + n * DAY
            w_end = w_start + DAY
            if w_end <= end:
                stats[i][0] += 1
                if any(w_start <= r < w_end for r in returns):
                    stats[i][1] += 1

    if not cohort_counts:
        return []

    first = min(cohort_counts)
    last = max(cohort_counts)
    result = []
    cur = first
    while cur <= last:
        users = cohort_counts.get(cur, 0)
        if cur in cohort_stats:
            st = cohort_stats[cur]
        else:
            st = [[0, 0] for _ in days]
        retention = []
        for i, n in enumerate(days):
            observed, retained = st[i]
            rate = None if observed == 0 else (retained * 10000) // observed
            retention.append({
                "day": n,
                "observed": observed,
                "retained": retained,
                "rate": rate,
            })
        result.append({
            "week": cur.isoformat(),
            "users": users,
            "retention": retention,
        })
        cur = cur + timedelta(days=7)
    return result

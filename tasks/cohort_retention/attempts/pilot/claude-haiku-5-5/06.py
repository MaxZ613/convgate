from datetime import datetime, timedelta


def solve(data):
    EPOCH = datetime(1970, 1, 1)
    ONE_SEC = timedelta(seconds=1)
    DAY = 86400

    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        hh = int(s[1:3])
        mm = int(s[4:6])
        return sign * (hh * 60 + mm)

    def parse_t(s):
        naive = datetime.fromisoformat(s[:19])
        off = parse_off(s[19:])
        return (naive - EPOCH - timedelta(minutes=off)) // ONE_SEC

    observed_until = parse_t(data["observed_until"])
    act_types = set(data.get("activity_types", []))
    close_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_off = {}
    for u in data.get("users", []):
        user_off[u["id"]] = parse_off(u["utc_offset"]) * 60

    events_by_user = {uid: [] for uid in user_off}
    for e in data.get("events", []):
        uid = e["user"]
        if uid not in events_by_user:
            continue
        events_by_user[uid].append((e["type"], parse_t(e["at"])))

    # Collect per-user cohort info
    records = []  # (sunday, start, end, returns)
    for uid, evs in events_by_user.items():
        closing = [t for (typ, t) in evs if typ in close_types]
        end = observed_until
        if closing:
            end = min(end, min(closing))
        acts = sorted(t for (typ, t) in evs if typ in act_types and t < end)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]
        local = start + user_off[uid]
        d = (EPOCH + timedelta(seconds=local)).date()
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        records.append((sunday, start, end, returns))

    if not records:
        return []

    min_week = min(r[0] for r in records)
    max_week = max(r[0] for r in records)

    by_week = {}
    for rec in records:
        by_week.setdefault(rec[0], []).append(rec)

    result = []
    week = min_week
    while week <= max_week:
        members = by_week.get(week, [])
        retention = []
        for N in days:
            observed = 0
            retained = 0
            for (_, start, end, returns) in members:
                day_start = start + N * DAY
                day_end = start + (N + 1) * DAY
                if day_end <= end:
                    observed += 1
                    if any(day_start <= r < day_end for r in returns):
                        retained += 1
            rate = (retained * 10000) // observed if observed > 0 else None
            retention.append({
                "day": N,
                "observed": observed,
                "retained": retained,
                "rate": rate,
            })
        result.append({
            "week": week.isoformat(),
            "users": len(members),
            "retention": retention,
        })
        week = week + timedelta(days=7)

    return result

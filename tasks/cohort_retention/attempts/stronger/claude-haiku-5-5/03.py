from datetime import datetime, timedelta, timezone

def _parse_ts(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> aware datetime (UTC)
    body, sign, hh, mm = s[:-6], s[-6], s[-5:-3], s[-2:]
    naive = datetime.strptime(s[:-6], "%Y-%m-%dT%H:%M:%S")
    off = timedelta(hours=int(hh), minutes=int(mm))
    if sign == "-":
        off = -off
    return (naive - off).replace(tzinfo=timezone.utc)

def _parse_off(s):
    sign, hh, mm = s[0], s[1:3], s[4:6]
    off = timedelta(hours=int(hh), minutes=int(mm))
    return -off if sign == "-" else off

def solve(data):
    observed_until = _parse_ts(data["observed_until"])
    activity = set(data["activity_types"])
    closing = set(data["closing_types"])
    days = list(data["days"])

    offsets = {}
    for u in data["users"]:
        offsets[u["id"]] = _parse_off(u["utc_offset"])

    by_user = {uid: [] for uid in offsets}
    for e in data["events"]:
        by_user.setdefault(e["user"], []).append(e)

    # per user: end of observation, start, returns
    info = []  # (uid, start_utc, end_utc, return_times_utc)
    for uid in offsets:
        evs = by_user.get(uid, [])
        parsed = [(_parse_ts(e["at"]), e["type"]) for e in evs]
        end = observed_until
        closes = [t for t, ty in parsed if ty in closing]
        if closes:
            c = min(closes)
            if c < end:
                end = c
        acts = sorted(t for t, ty in parsed if ty in activity and t < end)
        if not acts:
            continue
        start = acts[0]
        rets = acts[1:]
        info.append((uid, start, end, rets))

    def week_sunday(start_utc, off):
        local = start_utc + off
        # Python weekday: Monday=0..Sunday=6; days since Sunday:
        since_sun = (local.weekday() + 1) % 7
        d = local.date() - timedelta(days=since_sun)
        return d

    cohorts = {}
    for uid, start, end, rets in info:
        wk = week_sunday(start, offsets[uid])
        cohorts.setdefault(wk, []).append((start, end, rets))

    if not cohorts:
        return []

    first = min(cohorts)
    last = max(cohorts)
    result = []
    cur = first
    day_len = timedelta(hours=24)
    while cur <= last:
        members = cohorts.get(cur, [])
        retention = []
        for N in days:
            observed = 0
            retained = 0
            for start, end, rets in members:
                day_begin = start + day_len * N
                day_end = day_begin + day_len
                if day_end <= end:
                    observed += 1
                    if any(day_begin <= r < day_end for r in rets):
                        retained += 1
            rate = (retained * 10000) // observed if observed else None
            retention.append({"day": N, "observed": observed,
                              "retained": retained, "rate": rate})
        result.append({"week": cur.isoformat(), "users": len(members),
                       "retention": retention})
        cur = cur + timedelta(days=7)
    return result

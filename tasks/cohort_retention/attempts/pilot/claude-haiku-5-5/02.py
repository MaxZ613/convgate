from datetime import date


def _parse_dt(s):
    # "YYYY-MM-DDTHH:MM:SS+HH:MM" -> UTC seconds (on an ordinal-day based scale)
    y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
    H, M, S = int(s[11:13]), int(s[14:16]), int(s[17:19])
    sign = 1 if s[19] == '+' else -1
    oh, om = int(s[20:22]), int(s[23:25])
    off = sign * (oh * 3600 + om * 60)
    return date(y, m, d).toordinal() * 86400 + H * 3600 + M * 60 + S - off


def _parse_off(s):
    sign = 1 if s[0] == '+' else -1
    oh, om = int(s[1:3]), int(s[4:6])
    return sign * (oh * 3600 + om * 60)


def solve(data):
    DAY = 86400
    obs = _parse_dt(data["observed_until"])
    act_types = set(data.get("activity_types", []))
    close_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    user_off = {}
    for u in data.get("users", []):
        user_off[u["id"]] = _parse_off(u["utc_offset"])

    events_by_user = {uid: [] for uid in user_off}
    for e in data.get("events", []):
        uid = e["user"]
        if uid not in events_by_user:
            events_by_user[uid] = []
        events_by_user[uid].append((_parse_dt(e["at"]), e["type"]))

    # cohort ordinal (Sunday) -> stats
    cohorts = {}
    min_sun = None
    max_sun = None

    for uid, uoff in user_off.items():
        evs = events_by_user.get(uid, [])
        closing_times = [t for t, typ in evs if typ in close_types]
        end = obs
        if closing_times:
            end = min(end, min(closing_times))

        acts = sorted(t for t, typ in evs if t < end and typ in act_types)
        if not acts:
            continue
        start = acts[0]
        returns = acts[1:]

        loc_ord = (start + uoff) // DAY
        wd = date.fromordinal(loc_ord).weekday()
        sun = loc_ord - (wd + 1) % 7

        if sun not in cohorts:
            cohorts[sun] = {
                "users": 0,
                "obs": [0] * len(days),
                "ret": [0] * len(days),
            }
        c = cohorts[sun]
        c["users"] += 1
        if min_sun is None or sun < min_sun:
            min_sun = sun
        if max_sun is None or sun > max_sun:
            max_sun = sun

        for i, n in enumerate(days):
            lo = start + n * DAY
            hi = lo + DAY
            if hi <= end:
                c["obs"][i] += 1
                for r in returns:
                    if lo <= r < hi:
                        c["ret"][i] += 1
                        break

    if min_sun is None:
        return []

    result = []
    o = min_sun
    while o <= max_sun:
        week = date.fromordinal(o).isoformat()
        c = cohorts.get(o)
        if c is None:
            entry_users = 0
            ret_list = [
                {"day": n, "observed": 0, "retained": 0, "rate": None}
                for n in days
            ]
        else:
            entry_users = c["users"]
            ret_list = []
            for i, n in enumerate(days):
                ob = c["obs"][i]
                rt = c["ret"][i]
                rate = (rt * 10000) // ob if ob > 0 else None
                ret_list.append({"day": n, "observed": ob, "retained": rt, "rate": rate})
        result.append({"week": week, "users": entry_users, "retention": ret_list})
        o += 7
    return result

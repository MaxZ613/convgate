from datetime import date


def solve(data):
    def parse_off(s):
        sign = -1 if s[0] == '-' else 1
        hh = int(s[1:3])
        mm = int(s[4:6])
        return sign * (hh * 3600 + mm * 60)

    def parse_time(s):
        # returns UTC seconds (ordinal-based epoch)
        y = int(s[0:4]); mo = int(s[5:7]); d = int(s[8:10])
        h = int(s[11:13]); mi = int(s[14:16]); se = int(s[17:19])
        off = parse_off(s[19:])
        o = date(y, mo, d).toordinal()
        local = o * 86400 + h * 3600 + mi * 60 + se
        return local - off

    DAY = 86400
    obs = parse_time(data["observed_until"])
    act_types = set(data.get("activity_types", []))
    close_types = set(data.get("closing_types", []))
    days = list(data.get("days", []))

    offs = {}
    for u in data.get("users", []):
        offs[u["id"]] = parse_off(u["utc_offset"])

    closing = {}
    acts = {uid: [] for uid in offs}
    for e in data.get("events", []):
        uid = e["user"]
        if uid not in offs:
            continue
        t = parse_time(e["at"])
        typ = e["type"]
        if typ in close_types:
            if uid not in closing or t < closing[uid]:
                closing[uid] = t
        if typ in act_types:
            acts[uid].append(t)

    # cohort aggregates: ordinal of Sunday -> [users, observed list, retained list]
    agg = {}
    for uid, off in offs.items():
        end = obs
        if uid in closing and closing[uid] < end:
            end = closing[uid]
        times = sorted(t for t in acts[uid] if t < end)
        if not times:
            continue
        start = times[0]
        returns = times[1:]

        local_ord = (start + off) // DAY
        wd = date.fromordinal(local_ord).weekday()
        sunday = local_ord - (wd + 1) % 7

        if sunday not in agg:
            agg[sunday] = {"users": 0,
                           "obs": [0] * len(days),
                           "ret": [0] * len(days)}
        rec = agg[sunday]
        rec["users"] += 1
        for i, n in enumerate(days):
            day_start = start + n * DAY
            day_end = day_start + DAY
            if day_end <= end:
                rec["obs"][i] += 1
                if any(day_start <= r < day_end for r in returns):
                    rec["ret"][i] += 1

    if not agg:
        return []

    first = min(agg)
    last = max(agg)
    result = []
    c = first
    while c <= last:
        d = date.fromordinal(c).isoformat()
        if c in agg:
            rec = agg[c]
            retention = []
            for i, n in enumerate(days):
                ob = rec["obs"][i]
                rt = rec["ret"][i]
                rate = (rt * 10000) // ob if ob > 0 else None
                retention.append({"day": n, "observed": ob,
                                  "retained": rt, "rate": rate})
            result.append({"week": d, "users": rec["users"],
                           "retention": retention})
        else:
            result.append({"week": d, "users": 0,
                           "retention": [{"day": n, "observed": 0,
                                          "retained": 0, "rate": None}
                                         for n in days]})
        c += 7
    return result

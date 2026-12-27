from datetime import date, timedelta

WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _runs(cal, day, exc, hol):
    key = (cal["id"], day)
    if key in exc:
        return exc[key]
    if day in hol:
        wd = "sun"
    else:
        wd = WD[day.weekday()]
    if not (cal["from_d"] <= day <= cal["to_d"]):
        return False
    return wd in cal["wset"]


def solve(data):
    cals = {}
    for c in data["calendars"]:
        cals[c["id"]] = {
            "id": c["id"],
            "wset": set(c["weekdays"]),
            "from_d": date.fromisoformat(c["from"]),
            "to_d": date.fromisoformat(c["to"]),
        }
    exc = {}
    for e in data["exceptions"]:
        exc[(e["calendar"], date.fromisoformat(e["day"]))] = bool(e["runs"])
    hol = set(date.fromisoformat(h) for h in data["holidays"])
    upd = {}
    for u in data["updates"]:
        upd[(u["trip"], date.fromisoformat(u["day"]))] = u["delay"]

    now_s = data["now"]
    nd = date.fromisoformat(now_s[:10])
    nh, nm = int(now_s[11:13]), int(now_s[14:16])
    now_min = nd.toordinal() * 1440 + nh * 60 + nm
    within = data["within"]
    per_line = data["per_line"]

    def hm(t):
        h, m = t.split(":")
        return int(h) * 60 + int(m)

    # gather candidate departures: (planned_abs, line, trip, day, planned_abs_minutes, expected_abs or None)
    # window: planned could be early but expected later; we need planned range covering
    # possible expected values: expected = planned + delay, delay in [-60, 600]
    # so planned in [now - 600, now + within + 60]
    lo = now_min - 600 - 1
    hi = now_min + within + 60 + 1
    cands = []
    for t in data["trips"]:
        cal = cals[t["calendar"]]
        first = hm(t["first"])
        last = hm(t["last"])
        every = t["every"]
        # service days that could produce planned times in [lo, hi]
        start_ord = lo // 1440 - 2
        end_ord = hi // 1440 + 1
        for od in range(start_ord, end_ord + 1):
            day = date.fromordinal(od)
            if day < cal["from_d"] - timedelta(days=1) or day > cal["to_d"] + timedelta(days=1):
                continue
            if not _runs(cal, day, exc, hol):
                continue
            base = od * 1440
            k_lo = 0
            # departures at base + first + k*every <= base + last
            # restrict k to range that might fall in [lo, hi]
            kmin = max(0, -(-(lo - base - first) // every)) if lo - base - first > 0 else 0
            k = kmin
            while True:
                off = first + k * every
                if off > last:
                    break
                p = base + off
                if p > hi:
                    break
                if p >= lo:
                    delay = upd.get((t["id"], day), 0)
                    cancelled = (t["id"], day) in upd and upd[(t["id"], day)] is None
                    if cancelled:
                        exp = None
                    else:
                        d = upd.get((t["id"], day), 0)
                        if d is None:
                            d = 0
                        exp = p + max(d, 0) if d is not None else p
                        if d is not None and d < 0:
                            exp = p
                    cands.append((p, t["line"], t["id"], day, p, exp))
                k += 1

    # board filter
    chosen = []
    for p, line, tid, day, planned, exp in cands:
        if exp is None:
            # cancelled: planned must be in window
            if now_min < planned <= now_min + within:
                chosen.append((planned, line, tid, day, planned, None))
        else:
            if now_min < exp <= now_min + within:
                chosen.append((planned, line, tid, day, planned, exp))

    chosen.sort(key=lambda x: (x[0], x[1], x[2], x[3].toordinal()))

    out = []
    count = {}
    for planned, line, tid, day, pl, exp in chosen:
        if exp is not None:
            if count.get(line, 0) >= per_line:
                continue
            count[line] = count.get(line, 0) + 1

        def fmt(m):
            m = m % 1440
            return "%02d:%02d" % (m // 60, m % 60)

        out.append({
            "line": line,
            "trip": tid,
            "day": day.isoformat(),
            "planned": fmt(pl),
            "expected": None if exp is None else fmt(exp),
        })
    return out

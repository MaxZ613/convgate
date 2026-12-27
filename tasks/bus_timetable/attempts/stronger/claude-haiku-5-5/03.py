from datetime import date, timedelta

WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _parse_day(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def solve(data):
    calendars = {c["id"]: c for c in data.get("calendars", [])}
    exceptions = {}
    for e in data.get("exceptions", []):
        exceptions[(e["calendar"], _parse_day(e["day"]))] = e["runs"]
    holidays = set(_parse_day(h) for h in data.get("holidays", []))
    updates = {}
    for u in data.get("updates", []):
        updates[(u["trip"], _parse_day(u["day"]))] = u["delay"]

    now_s = data["now"]
    nd, nt = now_s.split(" ")
    now_day = _parse_day(nd)
    now_min = now_day.toordinal() * 1440 + _parse_hm(nt)
    within = data["within"]
    per_line = data["per_line"]

    def runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        c = calendars[cal_id]
        if not (_parse_day(c["from"]) <= day <= _parse_day(c["to"])):
            return False
        if day in holidays:
            wd = "sun"
        else:
            wd = WD[day.weekday()]
        return wd in c["weekdays"]

    # Candidate service days: any day whose departures could fall in the window.
    # Departure absolute time = service_day_ordinal*1440 + planned (planned may exceed 1440).
    lo = now_min - 1440 * 2
    hi = now_min + within + 1440
    lo_day = date.fromordinal(max(1, lo // 1440))
    hi_day = date.fromordinal(min(hi // 1440, date(2099, 12, 31).toordinal()))

    entries = []  # (planned_abs, line, trip_id, day_ord, planned_min, delay, cancelled)
    for t in data.get("trips", []):
        cal_id = t["calendar"]
        first = _parse_hm(t["first"])
        last = _parse_hm(t["last"])
        every = t["every"]
        line = t["line"]
        tid = t["id"]
        c = calendars[cal_id]
        cfrom = _parse_day(c["from"])
        cto = _parse_day(c["to"])
        start = max(lo_day, cfrom - timedelta(days=0))
        end = min(hi_day, cto)
        # also days with exceptions can be outside period
        extra_days = set(d for (cid, d) in exceptions if cid == cal_id and lo_day <= d <= hi_day)
        days = set()
        d = start
        while d <= end:
            days.add(d)
            d += timedelta(days=1)
        days |= extra_days
        for day in days:
            if not runs(cal_id, day):
                continue
            delay = updates.get((tid, day), 0)
            cancelled = (tid, day) in updates and updates[(tid, day)] is None
            base = day.toordinal() * 1440
            p = first
            while p <= last:
                planned_abs = base + p
                if planned_abs > hi:
                    break
                entries.append((planned_abs, line, tid, day, p, delay, cancelled))
                p += every

    entries.sort(key=lambda x: (x[0], x[1], x[2], x[3].toordinal()))

    # Build the board: filter by window considering expected time.
    result = []
    per_line_count = {}
    for planned_abs, line, tid, day, p, delay, cancelled in entries:
        if cancelled:
            expected_abs = None
            in_window = planned_abs > now_min and planned_abs <= now_min + within
            if not in_window:
                continue
            result.append((line, tid, day, p, None))
            continue
        exp_abs = planned_abs + max(delay if delay is not None else 0, 0) if False else planned_abs + delay
        # early departures happen at planned time
        exp_abs = planned_abs + max(delay, 0)
        if not (exp_abs > now_min and exp_abs <= now_min + within):
            continue
        cnt = per_line_count.get(line, 0)
        if cnt >= per_line:
            continue
        per_line_count[line] = cnt + 1
        result.append((line, tid, day, p, exp_abs))

    out = []
    for line, tid, day, p, exp_abs in result:
        planned_str = "%02d:%02d" % ((p // 60) % 24, p % 60)
        if exp_abs is None:
            expected_str = None
        else:
            e_min = exp_abs - (day.toordinal() * 1440)
            # expected absolute time relative to clock; compute actual clock time
            clock = exp_abs % 1440
            expected_str = "%02d:%02d" % (clock // 60, clock % 60)
        out.append({
            "line": line,
            "trip": tid,
            "day": day.isoformat(),
            "planned": planned_str,
            "expected": expected_str,
        })
    return out

from datetime import date, timedelta

WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def solve(data):
    calendars = {c["id"]: c for c in data.get("calendars", [])}
    exceptions = {}
    for e in data.get("exceptions", []):
        exceptions[(e["calendar"], _parse_date(e["day"]))] = bool(e["runs"])
    holidays = set(_parse_date(h) for h in data.get("holidays", []))
    updates = {}
    for u in data.get("updates", []):
        updates[(u["trip"], _parse_date(u["day"]))] = u["delay"]

    now_s = data["now"]
    nd, nt = now_s.split(" ")
    now_date = _parse_date(nd)
    now_min = now_date.toordinal() * 1440 + _parse_hm(nt)
    within = data["within"]
    per_line = data["per_line"]

    def runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        if day < _parse_date(cal["from"]) or day > _parse_date(cal["to"]):
            return False
        if day in holidays:
            wd = "sun"
        else:
            wd = WD[day.weekday()]
        return wd in cal["weekdays"]

    # Candidate service days: those within window of now.
    # Departure absolute time = service_day_ordinal*1440 + planned minutes.
    # Expected may be up to planned + delay; delays up to 600, so look back ~ 1 day+.
    lo = now_min - 1440 * 2
    hi = now_min + within + 1440
    candidates = []  # (planned_abs, line, trip_id, day, planned_min, expected_min or None)

    for t in data.get("trips", []):
        cal_id = t["calendar"]
        first = _parse_hm(t["first"])
        last = _parse_hm(t["last"])
        every = t["every"]
        line = t["line"]
        tid = t["id"]
        start_ord = now_date.toordinal() - 3
        end_ord = now_date.toordinal() + 2
        for od in range(start_ord, end_ord + 1):
            day = date.fromordinal(od)
            if not runs(cal_id, day):
                continue
            delay = updates.get((tid, day), 0)
            cancelled = (tid, day) in updates and updates[(tid, day)] is None
            planned_m = first
            while planned_m <= last:
                planned_abs = od * 1440 + planned_m
                if planned_abs > hi:
                    break
                if cancelled:
                    expected_abs = None
                    cond = planned_abs > now_min and planned_abs <= now_min + within
                    if cond:
                        candidates.append((planned_abs, line, tid, day, planned_m, None))
                else:
                    d = delay if delay is not None else 0
                    if d < 0:
                        d = 0
                    expected_abs = planned_abs + d
                    if expected_abs > now_min and expected_abs <= now_min + within:
                        candidates.append((planned_abs, line, tid, day, planned_m, expected_abs))
                planned_m += every

    candidates.sort(key=lambda c: (c[0], c[1], c[2], c[3].toordinal()))

    result = []
    counts = {}
    for planned_abs, line, tid, day, planned_m, expected_abs in candidates:
        if expected_abs is not None:
            if counts.get(line, 0) >= per_line:
                continue
            counts[line] = counts.get(line, 0) + 1
            exp_str = "%02d:%02d" % ((expected_abs % 1440) // 60, expected_abs % 60)
        else:
            exp_str = None
        result.append({
            "line": line,
            "trip": tid,
            "day": day.isoformat(),
            "planned": "%02d:%02d" % ((planned_m % 1440) // 60, planned_m % 60),
            "expected": exp_str,
        })
    return result

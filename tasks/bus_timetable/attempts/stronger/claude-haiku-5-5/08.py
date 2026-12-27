from datetime import date, timedelta

WEEKDAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _parse_now(s):
    d, t = s.split(" ")
    return _parse_date(d), _parse_hm(t)


def solve(data):
    calendars = {}
    for c in data.get("calendars", []):
        calendars[c["id"]] = {
            "weekdays": set(c["weekdays"]),
            "from": _parse_date(c["from"]),
            "to": _parse_date(c["to"]),
        }

    exceptions = {}
    for e in data.get("exceptions", []):
        exceptions[(e["calendar"], _parse_date(e["day"]))] = bool(e["runs"])

    holidays = set(_parse_date(h) for h in data.get("holidays", []))

    updates = {}
    for u in data.get("updates", []):
        updates[(u["trip"], _parse_date(u["day"]))] = u["delay"]

    now_day, now_min = _parse_now(data["now"])
    now_abs = now_day.toordinal() * 1440 + now_min
    within = data["within"]
    per_line = data["per_line"]

    def runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        if not (cal["from"] <= day <= cal["to"]):
            return False
        if day in holidays:
            return "sun" in cal["weekdays"] or True if False else ("sun" in cal["weekdays"] or True) and True
        wd = WEEKDAY_NAMES[day.weekday()]
        return wd in cal["weekdays"]

    def day_runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        if not (cal["from"] <= day <= cal["to"]):
            return False
        if day in holidays:
            return True if "sun" in cal["weekdays"] or True else False
        return WEEKDAY_NAMES[day.weekday()] in cal["weekdays"]

    def service_runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        if not (cal["from"] <= day <= cal["to"]):
            return False
        if day in holidays:
            return "sun" in cal["weekdays"]
        return WEEKDAY_NAMES[day.weekday()] in cal["weekdays"]

    candidates = []
    window_lo = now_abs
    window_hi = now_abs + within
    from datetime import timedelta as _td

    for trip in data.get("trips", []):
        tid = trip["id"]
        line = trip["line"]
        cal_id = trip["calendar"]
        first = _parse_hm(trip["first"])
        last = _parse_hm(trip["last"])
        every = trip["every"]
        if cal_id not in calendars:
            continue
        base_day = now_day - _td(days=2)
        for k in range(0, 6):
            day = base_day + _td(days=k)
            if not service_runs(cal_id, day):
                continue
            day_abs = day.toordinal() * 1440
            planned_off = first
            while planned_off <= last:
                planned_abs = day_abs + planned_off
                delay = updates.get((tid, day), 0) if (tid, day) in updates else 0
                cancelled = (tid, day) in updates and updates[(tid, day)] is None
                if cancelled:
                    exp_abs = planned_abs
                else:
                    d = updates.get((tid, day), 0)
                    if d is None:
                        d = 0
                    exp_abs = planned_abs + max(d, 0)
                    if d < 0:
                        exp_abs = planned_abs
                if cancelled:
                    on_board = window_lo < planned_abs <= window_hi
                else:
                    on_board = window_lo < exp_abs <= window_hi
                if on_board:
                    candidates.append({
                        "line": line,
                        "trip": tid,
                        "day": day,
                        "planned_abs": planned_abs,
                        "exp_abs": None if cancelled else exp_abs,
                        "cancelled": cancelled,
                    })
                planned_off += every

    candidates.sort(key=lambda c: (c["planned_abs"], c["line"], c["trip"], c["day"].toordinal()))

    result = []
    counts = {}
    for c in candidates:
        line = c["line"]
        if c["cancelled"]:
            result.append(c)
            continue
        n = counts.get(line, 0)
        if n < per_line:
            counts[line] = n + 1
            result.append(c)

    out = []
    for c in result:
        def fmt(absm):
            return "%02d:%02d" % ((absm % 1440) // 60, (absm % 1440) % 60)
        planned_min = c["planned_abs"] % 1440
        out.append({
            "line": c["line"],
            "trip": c["trip"],
            "day": c["day"].isoformat(),
            "planned": "%02d:%02d" % (planned_min // 60, planned_min % 60),
            "expected": None if c["cancelled"] else "%02d:%02d" % ((c["exp_abs"] % 1440) // 60, (c["exp_abs"] % 1440) % 60),
        })
    return out

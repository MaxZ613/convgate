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
    holidays = {_parse_date(h) for h in data.get("holidays", [])}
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

    # Candidate service days: any day within reach of the window.
    # Planned times range up to 29:59 relative to service day start,
    # delays up to 600 min. Look at service days from now-2 days to now+1 day.
    departures = []  # (planned_abs, line, trip_id, day, planned_min, expected_abs or None)
    lo_day = now_date - timedelta(days=2)
    hi_day = now_date + timedelta(days=2)
    trips = data.get("trips", [])
    for trip in trips:
        cal_id = trip["calendar"]
        first = _parse_hm(trip["first"])
        last = _parse_hm(trip["last"])
        every = trip["every"]
        day = lo_day
        while day <= hi_day:
            if runs(cal_id, day):
                base = day.toordinal() * 1440
                upd_key = (trip["id"], day)
                cancelled = upd_key in updates and updates[upd_key] is None
                delay = updates.get(upd_key) if upd_key in updates else None
                t = first
                while t <= last:
                    planned_abs = base + t
                    if cancelled:
                        exp_abs = None
                    else:
                        d = delay if delay is not None else 0
                        exp_abs = planned_abs + max(d, 0) if d >= 0 else planned_abs + 0
                        if delay is not None and delay < 0:
                            exp_abs = planned_abs
                        elif delay is not None:
                            exp_abs = planned_abs + delay
                    departures.append((planned_abs, trip["line"], trip["id"], day,
                                       t, exp_abs))
                    t += every
            day += timedelta(days=1)

    # Keep only those on the board.
    board = []
    for item in departures:
        planned_abs, line, tid, day, pmin, exp_abs = item
        if exp_abs is None:
            ref = planned_abs
            cancelled = True
        else:
            ref = exp_abs
            cancelled = False
        if now_min < ref <= now_min + within:
            board.append((planned_abs, line, tid, day, pmin, exp_abs))

    board.sort(key=lambda x: (x[0], x[1], x[2], x[3].toordinal()))

    result = []
    count = {}
    for planned_abs, line, tid, day, pmin, exp_abs in board:
        if exp_abs is None:
            result.append({
                "line": line,
                "trip": tid,
                "day": day.isoformat(),
                "planned": f"{(pmin // 60) % 24:02d}:{pmin % 60:02d}",
                "expected": None,
            })
            continue
        if count.get(line, 0) >= per_line:
            continue
        count[line] = count.get(line, 0) + 1
        emin = exp_abs - day.toordinal() * 1440
        result.append({
            "line": line,
            "trip": tid,
            "day": day.isoformat(),
            "planned": f"{(pmin // 60) % 24:02d}:{pmin % 60:02d}",
            "expected": f"{(emin // 60) % 24:02d}:{emin % 60:02d}",
        })
    return result

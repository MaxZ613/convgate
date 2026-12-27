from datetime import date, datetime, timedelta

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
        exceptions[(e["calendar"], _parse_date(e["day"]))] = e["runs"]
    holidays = {_parse_date(h) for h in data.get("holidays", [])}
    updates = {}
    for u in data.get("updates", []):
        updates[(u["trip"], _parse_date(u["day"]))] = u["delay"]

    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    def calendar_runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        if day in holidays:
            return False
        cal = calendars[cal_id]
        if not (_parse_date(cal["from"]) <= day <= _parse_date(cal["to"])):
            return False
        return WD[day.weekday()] in cal["weekdays"]

    # Candidate service days: any day whose absolute planned time could be in window.
    # Departure absolute time = service_day_midnight + planned minutes.
    window_start = now
    window_end = now + timedelta(minutes=within)
    earliest_day = (window_start - timedelta(days=2)).date()
    latest_day = window_end.date()

    deps = []  # (planned_abs_datetime, line, trip_id, day, planned_min, delay)
    day = earliest_day
    while day <= latest_day:
        midnight = datetime(day.year, day.month, day.day)
        for trip in data.get("trips", []):
            if not calendar_runs(trip["calendar"], day):
                continue
            first = _parse_hm(trip["first"])
            last = _parse_hm(trip["last"])
            every = trip["every"]
            delay = updates.get((trip["id"], day), 0)
            cancelled = (trip["id"], day) in updates and updates[(trip["id"], day)] is None
            if delay is None:
                cancelled = True
                delay = 0
            t = first
            while t <= last:
                planned_abs = midnight + timedelta(minutes=t)
                if cancelled:
                    expected_abs = None
                else:
                    d = max(delay, 0)  # early departures leave at planned time
                    expected_abs = planned_abs + timedelta(minutes=d)
                deps.append({
                    "line": trip["line"],
                    "trip": trip["id"],
                    "day": day,
                    "planned_abs": planned_abs,
                    "expected_abs": expected_abs,
                    "cancelled": cancelled,
                })
                t += every
        day += timedelta(days=1)

    # Filter to board window (on expected time, or planned if cancelled).
    board_candidates = []
    for d in deps:
        ref = d["planned_abs"] if d["cancelled"] else d["expected_abs"]
        if window_start < ref <= window_end:
            board_candidates.append(d)

    board_candidates.sort(key=lambda d: (
        d["planned_abs"], d["line"], d["trip"], d["day"]
    ))

    counts = {}
    result = []
    for d in board_candidates:
        if d["cancelled"]:
            result.append(d)
            continue
        c = counts.get(d["line"], 0)
        if c < per_line:
            counts[d["line"]] = c + 1
            result.append(d)

    out = []
    for d in result:
        planned = d["planned_abs"]
        exp = d["expected_abs"]
        out.append({
            "line": d["line"],
            "trip": d["trip"],
            "day": d["day"].isoformat(),
            "planned": f"{planned.hour:02d}:{planned.minute:02d}",
            "expected": None if exp is None else f"{exp.hour:02d}:{exp.minute:02d}",
        })
    return out

from datetime import date, datetime, timedelta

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
    holidays = {_parse_day(h) for h in data.get("holidays", [])}
    updates = {}
    for u in data.get("updates", []):
        updates[(u["trip"], _parse_day(u["day"]))] = u["delay"]
    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    within = data["within"]
    per_line = data["per_line"]

    def calendar_runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        if day in holidays:
            wd = "sun"
        else:
            wd = WD[day.weekday()]
        cal = calendars[cal_id]
        if not (_parse_day(cal["from"]) <= day <= _parse_day(cal["to"])):
            return False
        return wd in cal["weekdays"]

    # Candidate service days: any day within reach of now.
    # Departures on service day D happen at D 00:00 + minutes (up to 29:59).
    # Expected/planned times relevant are within [now - something, now + within].
    base = datetime.combine(now.date(), datetime.min.time())
    candidates = []
    for k in range(-2, 3):
        candidates.append(now.date() + timedelta(days=k))

    entries = []  # (planned_abs_minutes, line, trip_id, day, planned_min, expected_min_or_None, sort key)
    lo = now - timedelta(minutes=0)
    hi_dt = now + timedelta(minutes=within)

    for trip in data.get("trips", []):
        tid = trip["id"]
        line = trip["line"]
        cal_id = trip["calendar"]
        first = _parse_hm(trip["first"])
        last = _parse_hm(trip["last"])
        every = trip["every"]
        for sd in candidates:
            if not calendar_runs(cal_id, sd):
                continue
            base_sd = datetime.combine(sd, datetime.min.time())
            delay = updates.get((tid, sd), 0)
            cancelled = (tid, sd) in updates and updates[(tid, sd)] is None
            t = first
            while t <= last:
                planned_dt = base_sd + timedelta(minutes=t)
                if cancelled:
                    expected_dt = None
                    eff = planned_dt
                    on_board = (planned_dt > now and planned_dt <= hi_dt)
                else:
                    if delay is None:
                        delay = 0
                    exp_dt = planned_dt + timedelta(minutes=max(delay, 0))
                    expected_dt = exp_dt
                    eff = exp_dt
                    on_board = (exp_dt > now and exp_dt <= hi_dt)
                if on_board:
                    entries.append({
                        "line": line,
                        "trip": tid,
                        "day": sd.isoformat(),
                        "planned_dt": planned_dt,
                        "expected_dt": expected_dt,
                        "cancelled": cancelled,
                    })
                t += every

    entries.sort(key=lambda e: (e["planned_dt"], e["line"], e["trip"], e["day"]))

    result = []
    counts = {}
    for e in entries:
        if e["cancelled"]:
            result.append(e)
            continue
        c = counts.get(e["line"], 0)
        if c < per_line:
            counts[e["line"]] = c + 1
            result.append(e)

    out = []
    for e in result:
        p = e["planned_dt"]
        planned_str = f"{p.hour:02d}:{p.minute:02d}"
        if e["cancelled"]:
            exp_str = None
        else:
            x = e["expected_dt"]
            exp_str = f"{x.hour:02d}:{x.minute:02d}"
        out.append({
            "line": int(e["line"]),
            "trip": e["trip"],
            "day": e["day"],
            "planned": planned_str,
            "expected": exp_str,
        })
    return out

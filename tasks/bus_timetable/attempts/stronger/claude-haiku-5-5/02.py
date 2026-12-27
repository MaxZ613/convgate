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

    def calendar_runs(cal_id, day):
        key = (cal_id, day)
        if key in exceptions:
            return exceptions[key]
        cal = calendars[cal_id]
        if not (cal["from"] <= day <= cal["to"]):
            return False
        if day in holidays:
            return "sun" in cal["weekdays"]
        return WEEKDAY_NAMES[day.weekday()] in cal["weekdays"]

    now_day, now_min = _parse_now(data["now"])
    now_abs = now_day.toordinal() * 1440 + now_min
    within = data["within"]
    per_line = data["per_line"]

    # Service days that can contribute: a departure at absolute time T lies on
    # service day D with planned minute offset in [0, 1800). Consider service
    # days from (now_day - 2) to (now_day + 2) to cover delays and past-midnight.
    candidates = []
    for trip in data.get("trips", []):
        first = _parse_hm(trip["first"])
        last = _parse_hm(trip["last"])
        every = trip["every"]
        line = trip["line"]
        tid = trip["id"]
        cal_id = trip["calendar"]
        for offset in range(-2, 3):
            day = now_day + timedelta(days=offset)
            if not calendar_runs(cal_id, day):
                continue
            base = day.toordinal() * 1440
            upd_key = (tid, day)
            has_upd = upd_key in updates
            delay = updates.get(upd_key)
            t = first
            while t <= last:
                planned_abs = base + t
                if has_upd:
                    if delay is None:
                        expected_abs = None
                    else:
                        expected_abs = planned_abs + delay
                        if expected_abs < planned_abs and False:
                            pass
                else:
                    expected_abs = planned_abs
                if delay is not None and has_upd:
                    # early departures leave at planned time
                    if delay < 0:
                        expected_abs = planned_abs
                candidates.append({
                    "line": line,
                    "trip": tid,
                    "day": day,
                    "planned_abs": planned_abs,
                    "expected_abs": expected_abs,
                })
                t += every

    board = []
    for c in candidates:
        if c["expected_abs"] is None:
            # cancelled: on board if planned time within window
            ref = c["planned_abs"]
            if now_abs < ref <= now_abs + within:
                board.append(c)
        else:
            ref = c["expected_abs"]
            if now_abs < ref <= now_abs + within:
                board.append(c)

    board.sort(key=lambda c: (
        c["planned_abs"],
        c["line"],
        c["trip"],
        c["day"].toordinal(),
    ))

    counts = {}
    result = []
    for c in board:
        if c["expected_abs"] is not None:
            n = counts.get(c["line"], 0)
            if n >= per_line:
                continue
            counts[c["line"]] = n + 1
        planned_min = c["planned_abs"] % 1440
        if c["expected_abs"] is None:
            expected_str = None
        else:
            em = c["expected_abs"] % 1440
            expected_str = "%02d:%02d" % (em // 60, em % 60)
        result.append({
            "line": c["line"],
            "trip": c["trip"],
            "day": c["day"].isoformat(),
            "planned": "%02d:%02d" % (planned_min // 60, planned_min % 60),
            "expected": expected_str,
        })
    return result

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
        exceptions[(e["calendar"], _parse_date(e["day"]))] = e["runs"]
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
        c = calendars[cal_id]
        if day < _parse_date(c["from"]) or day > _parse_date(c["to"]):
            return False
        if day in holidays:
            return "sun" in c["weekdays"]
        return WD[day.weekday()] in c["weekdays"]

    # Candidate service days: from now minus 1 day (for times past midnight) to now + 1 day
    # Absolute minute values: day.toordinal()*1440 + service minute
    lo = now_date.toordinal() - 2
    hi = now_date.toordinal() + 2
    departures = []
    for trip in data.get("trips", []):
        cal_id = trip["calendar"]
        first = _parse_hm(trip["first"])
        last = _parse_hm(trip["last"])
        every = trip["every"]
        for od in range(lo, hi + 1):
            day = date.fromordinal(od)
            if not runs(cal_id, day):
                continue
            delay = updates.get((trip["id"], day), 0)
            cancelled = (trip["id"], day) in updates and updates[(trip["id"], day)] is None
            t = first
            while t <= last:
                planned_abs = od * 1440 + t
                if cancelled:
                    expected_abs = planned_abs
                else:
                    d = delay if delay is not None else 0
                    expected_abs = planned_abs + max(d, 0)
                departures.append({
                    "line": trip["line"],
                    "trip": trip["id"],
                    "day": day,
                    "planned_abs": planned_abs,
                    "expected_abs": expected_abs,
                    "cancelled": cancelled,
                    "planned_t": t,
                    "expected_t": (expected_abs - od * 1440),
                })
                t += every

    # Filter for board window: expected later than now and within `within` minutes
    cand = []
    for dep in departures:
        if dep["cancelled"]:
            ref = dep["planned_abs"]
        else:
            ref = dep["expected_abs"]
        if now_min < ref <= now_min + within:
            cand.append(dep)

    cand.sort(key=lambda x: (x["planned_abs"], x["line"], x["trip"], x["day"]))

    count = {}
    result = []
    for dep in cand:
        line = dep["line"]
        if dep["cancelled"]:
            pass
        else:
            c = count.get(line, 0)
            if c >= per_line:
                continue
            count[line] = c + 1
        planned_str = "%02d:%02d" % (dep["planned_t"] // 60 % 24, dep["planned_t"] % 60)
        if dep["cancelled"]:
            expected_str = None
        else:
            et = dep["expected_t"]
            expected_str = "%02d:%02d" % ((et // 60) % 24, et % 60)
        result.append({
            "line": line,
            "trip": dep["trip"],
            "day": dep["day"].isoformat(),
            "planned": planned_str,
            "expected": expected_str,
        })
    return result

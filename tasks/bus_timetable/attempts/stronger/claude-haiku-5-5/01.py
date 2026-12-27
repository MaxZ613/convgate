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
        if day < cal["from"] or day > cal["to"]:
            return False
        if day in holidays:
            return "sun" in cal["weekdays"]
        return WEEKDAY_NAMES[day.weekday()] in cal["weekdays"]

    # Candidate service days: those within window around now.
    # Planned times can be up to 29:59 after service day start, so look back 2 days.
    candidates = []
    base = now_day.toordinal()
    lo_abs = now_abs
    hi_abs = now_abs + within
    for off in range(-2, within // 1440 + 3):
        sd = date.fromordinal(base + off)
        sd_ord = sd.toordinal()
        for t in data.get("trips", []):
            first = _parse_hm(t["first"])
            last = _parse_hm(t["last"])
            every = t["every"]
            if not runs(t["calendar"], sd):
                continue
            # planned times: sd_ord*1440 + first + k*every, k>=0, <= last
            # expected may differ by delay (up to +600 late, -60 early)
            # select planned abs times in [lo_abs - 660, hi_abs + 660]
            start_abs = sd_ord * 1440
            low = lo_abs - 700 - start_abs
            high = hi_abs + 700 - start_abs
            if high < first or low > last:
                continue
            k_min = 0
            if low > first:
                k_min = (low - first + every - 1) // every
            k = k_min
            while True:
                rel = first + k * every
                if rel > last:
                    break
                if rel > high:
                    break
                planned_abs = start_abs + rel
                candidates.append((t, sd, rel, planned_abs))
                k += 1

    # Build departure records
    deps = []
    for t, sd, rel, planned_abs in candidates:
        upd_key = (t["id"], sd)
        cancelled = False
        delay = 0
        if upd_key in updates:
            d = updates[upd_key]
            if d is None:
                cancelled = True
            else:
                delay = d
        if cancelled:
            expected_abs = None
            sort_t = planned_abs
            visible = (planned_abs > now_abs and planned_abs <= now_abs + within)
        else:
            exp_abs = planned_abs + max(delay, 0)
            expected_abs = exp_abs
            sort_t = planned_abs
            visible = (exp_abs > now_abs and exp_abs <= now_abs + within)
        if not visible:
            continue
        deps.append({
            "line": t["line"],
            "trip": t["id"],
            "day": sd,
            "planned_abs": planned_abs,
            "expected_abs": expected_abs,
            "cancelled": cancelled,
        })

    deps.sort(key=lambda x: (x["planned_abs"], x["line"], x["trip"], x["day"].toordinal()))

    result = []
    counts = {}
    for d in deps:
        line = d["line"]
        if not d["cancelled"]:
            c = counts.get(line, 0)
            if c >= per_line:
                continue
            counts[line] = c + 1
        planned_min = d["planned_abs"] % 1440
        if d["expected_abs"] is None:
            exp_str = None
        else:
            em = d["expected_abs"] % 1440
            exp_str = "%02d:%02d" % (em // 60, em % 60)
        result.append({
            "line": line,
            "trip": d["trip"],
            "day": d["day"].isoformat(),
            "planned": "%02d:%02d" % (planned_min // 60, planned_min % 60),
            "expected": exp_str,
        })
    return result

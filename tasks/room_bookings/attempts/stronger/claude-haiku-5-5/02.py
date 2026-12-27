from datetime import date, timedelta, datetime


def _parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_time(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _fmt_time(mins):
    return "%02d:%02d" % (mins // 60, mins % 60)


def _series_dates(s):
    """Return list of series dates (date objects), ordered, respecting stop/times.
    Only dates are generated up to a bound; caller filters by period.
    """
    first = _parse_date(s["first"])
    stop = _parse_date(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    out = []

    if s["repeat"] == "weekly":
        weekdays = sorted(set(s["weekdays"]))
        # monday of the calendar week containing first
        monday0 = first - timedelta(days=first.weekday())
        k = 0
        # generate until we exceed a safe horizon or hit limits
        while True:
            wk_monday = monday0 + timedelta(weeks=every * k)
            wk_dates = []
            for wd in weekdays:
                d = wk_monday + timedelta(days=wd - 1)
                if d < first:
                    continue
                wk_dates.append(d)
            wk_dates.sort()
            done = False
            for d in wk_dates:
                if stop is not None and d >= stop:
                    done = True
                    break
                out.append(d)
                if times is not None and len(out) >= times:
                    done = True
                    break
            if done:
                break
            if stop is not None and wk_monday > stop + timedelta(days=8):
                break
            if len(out) == 0 and wk_monday > first + timedelta(days=4000):
                break
            k += 1
            if k > 100000:
                break
    else:
        day = first.day
        y, m = first.year, first.month
        steps = 0
        while True:
            # check day existence
            try:
                d = date(y, m, day)
            except ValueError:
                d = None
            if d is not None:
                if stop is not None and d >= stop:
                    break
                out.append(d)
                if times is not None and len(out) >= times:
                    break
            # advance
            m += every
            while m > 12:
                m -= 12
                y += 1
            steps += 1
            if stop is not None and date(y, m, 1) > stop + timedelta(days=40):
                break
            if steps > 100000:
                break
    return out


def solve(data):
    p_from = _parse_date(data["from"])
    p_to = _parse_date(data["to"])
    closed = set(_parse_date(x) for x in data["closed"])
    gap_of = {r["name"]: r["gap"] for r in data["rooms"]}
    room_names = [r["name"] for r in data["rooms"]]

    bookings = []  # dicts
    for idx, s in enumerate(data["series"]):
        skip = set(_parse_date(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_parse_date(mv["date"])] = (
                _parse_date(mv["to_date"]),
                _parse_time(mv["to_start"]),
            )
        start = _parse_time(s["start"])
        minutes = s["minutes"]
        for sd in _series_dates(s):
            if sd in skip:
                continue
            if sd in moves:
                day, st = moves[sd]
                moved = True
            else:
                day, st = sd, start
                moved = False
            if day < p_from or day > p_to or day in closed:
                continue
            bookings.append({
                "day": day,
                "start_min": st,
                "abs_start": datetime(day.year, day.month, day.day).toordinal() * 1440 + st,
                "minutes": minutes,
                "room": s["room"],
                "series": s["id"],
                "priority": s["priority"],
                "moved": moved,
                "series_idx": idx,
                "sdate": sd,
            })

    bookings.sort(key=lambda b: (
        -b["priority"],
        1 if b["moved"] else 0,
        b["series_idx"],
        b["sdate"],
    ))

    granted_by_room = {name: [] for name in room_names}  # list of (start, end, series)
    results = []
    for b in bookings:
        room = b["room"]
        gap = gap_of[room]
        s0 = b["abs_start"]
        e0 = s0 + b["minutes"]
        blocked = None
        best_start = None
        for (gs, ge, gser) in granted_by_room[room]:
            # clash if overlap or fewer than gap minutes between
            if s0 < ge + gap and gs < e0 + gap:
                if best_start is None or gs < best_start:
                    best_start = gs
                    blocked = gser
        granted = blocked is None
        if granted:
            granted_by_room[room].append((s0, e0, b["series"]))
        results.append({
            "date": b["day"].isoformat(),
            "start": _fmt_time(b["start_min"]),
            "room": room,
            "series": b["series"],
            "granted": granted,
            "blocked_by": None if granted else blocked,
            "_seq": len(results),
        })

    results.sort(key=lambda r: (r["date"], r["start"], r["room"], r["_seq"]))
    for r in results:
        del r["_seq"]
    return results

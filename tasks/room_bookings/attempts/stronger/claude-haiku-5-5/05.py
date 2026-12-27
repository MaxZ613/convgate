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
    """Generate dates of the series (ordered), respecting stop and times."""
    first = _parse_date(s["first"])
    stop = _parse_date(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    result = []

    def ok(d):
        if stop is not None and d >= stop:
            return False
        return True

    if s["repeat"] == "weekly":
        weekdays = sorted(s["weekdays"])
        # Monday of the week containing first
        monday = first - timedelta(days=first.weekday())
        k = 0
        # Safety bound: dates within reasonable range
        while True:
            wk_start = monday + timedelta(weeks=k * every)
            cands = []
            for wd in weekdays:
                d = wk_start + timedelta(days=wd - 1)
                if d < first:
                    continue
                cands.append(d)
            cands.sort()
            for d in cands:
                if not ok(d):
                    return result
                result.append(d)
                if times is not None and len(result) >= times:
                    return result
            k += 1
            if stop is not None and wk_start >= stop:
                return result
            if k > 100000:
                return result
    else:
        day = first.day
        y, m = first.year, first.month
        idx = 0
        while True:
            # months step: month index from first
            mi = (first.year * 12 + first.month - 1) + idx * every
            yy, mm = divmod(mi, 12)
            # check day exists
            import calendar
            if day <= calendar.monthrange(yy, mm + 1)[1]:
                d = date(yy, mm + 1, day)
                if d >= first:
                    if not ok(d):
                        return result
                    result.append(d)
                    if times is not None and len(result) >= times:
                        return result
            idx += 1
            if stop is not None and date(yy, mm + 1, 1) >= stop:
                return result
            if idx > 100000:
                return result


def solve(data):
    period_from = _parse_date(data["from"])
    period_to = _parse_date(data["to"])
    closed = set(_parse_date(x) for x in data.get("closed", []))
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    def in_period(d):
        return period_from <= d <= period_to and d not in closed

    # Build bookings
    # booking: dict with fields
    bookings = []
    for sidx, s in enumerate(series_list):
        skip = set(_parse_date(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_parse_date(mv["date"])] = (
                _parse_date(mv["to_date"]),
                _parse_time(mv["to_start"]),
            )
        start = _parse_time(s["start"])
        minutes = s["minutes"]
        for d in _series_dates(s):
            if d in skip:
                continue
            if d in moves:
                day, st = moves[d]
                moved = True
            else:
                day, st = d, start
                moved = False
            if not in_period(day):
                continue
            bookings.append({
                "sidx": sidx,
                "orig": d,
                "day": day,
                "start": st,
                "end_abs": day.toordinal() * 1440 + st + minutes,
                "start_abs": day.toordinal() * 1440 + st,
                "room": s["room"],
                "series": s["id"],
                "priority": s["priority"],
                "moved": moved,
            })

    order = sorted(
        range(len(bookings)),
        key=lambda i: (
            -bookings[i]["priority"],
            1 if bookings[i]["moved"] else 0,
            bookings[i]["sidx"],
            bookings[i]["orig"].toordinal(),
        ),
    )

    granted_by_room = {r: [] for r in rooms}
    results = [None] * len(bookings)

    for i in order:
        b = bookings[i]
        gap = rooms.get(b["room"], 0)
        blocker = None
        for g in granted_by_room[b["room"]]:
            # clash if intervals within gap
            if b["start_abs"] < g["end_abs"] + gap and g["start_abs"] < b["end_abs"] + gap:
                if blocker is None or g["start_abs"] < blocker["start_abs"]:
                    blocker = g
        if blocker is None:
            granted_by_room[b["room"]].append(b)
            results[i] = {"granted": True, "blocked_by": None}
        else:
            results[i] = {"granted": False, "blocked_by": blocker["series"]}

    out = []
    for i, b in enumerate(bookings):
        out.append((
            b["day"],
            b["start"],
            b["room"],
            i,
            {
                "date": b["day"].isoformat(),
                "start": _fmt_time(b["start"]),
                "room": b["room"],
                "series": b["series"],
                "granted": results[i]["granted"],
                "blocked_by": results[i]["blocked_by"],
            },
        ))
    out.sort(key=lambda t: (t[0].toordinal(), t[1], t[2], t[3]))
    return [t[4] for t in out]

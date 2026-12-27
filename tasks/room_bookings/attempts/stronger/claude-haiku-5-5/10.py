from datetime import date, time, timedelta


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _t(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _ts(minutes_abs):
    # minutes since midnight of a given day, may exceed 1440; used for comparisons
    return minutes_abs


def _series_dates(s, lo, hi):
    """Return the list of series dates (sorted) that lie within [lo, hi]
    considering stop and times. Each date is a date object."""
    first = _d(s["first"])
    stop = _d(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    out = []

    if s["repeat"] == "weekly":
        wds = set(s["weekdays"])
        # Monday of the calendar week containing first
        week0 = first - timedelta(days=first.weekday())
        k = 0
        # iterate weeks until beyond hi (or stop)
        while True:
            wk = week0 + timedelta(weeks=every * k)
            if wk > hi:
                break
            for wd in sorted(wds):
                dt = wk + timedelta(days=wd - 1)
                if dt < first:
                    continue
                out.append(dt)
            k += 1
            if k > 100000:
                break
        out = sorted(set(out))
    else:
        # monthly
        y, m, day = first.year, first.month, first.day
        mi = 0
        while True:
            yy = y + (m - 1 + every * mi) // 12
            mm = (m - 1 + every * mi) % 12 + 1
            if date(yy, mm, 1) > hi:
                break
            try:
                dt = date(yy, mm, day)
                if dt >= first:
                    out.append(dt)
            except ValueError:
                pass
            mi += 1
            if mi > 100000:
                break
        out = sorted(out)

    # apply stop and times
    res = []
    for dt in out:
        if stop is not None and dt >= stop:
            break
        if times is not None and len(res) >= times:
            break
        res.append(dt)
    return res


def solve(data):
    p_from = _d(data["from"])
    p_to = _d(data["to"])
    closed = set(_d(x) for x in data["closed"])
    gap_of = {r["name"]: r["gap"] for r in data["rooms"]}
    room_names = sorted(gap_of.keys())

    # Build candidate bookings
    # booking: dict with keys
    bookings = []
    order_idx = 0
    for si, s in enumerate(data["series"]):
        dates = _series_dates(s, p_from, p_to)
        skip = set(_d(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_d(mv["date"])] = mv
        start_m = _t(s["start"])
        minutes = s["minutes"]
        for dt in dates:
            if dt in skip:
                continue
            if dt in moves:
                mv = moves[dt]
                day = _d(mv["to_date"])
                st = _t(mv["to_start"])
                moved = True
            else:
                day = dt
                st = start_m
                moved = False
            if day < p_from or day > p_to or day in closed:
                continue
            abs_start = (day - p_from).days * 1440 + st
            bookings.append({
                "series": s["id"],
                "room": s["room"],
                "priority": s["priority"],
                "moved": moved,
                "si": si,
                "sdate": dt,
                "day": day,
                "start_min": st,
                "abs_start": abs_start,
                "abs_end": abs_start + minutes,
                "granted": False,
                "blocked_by": None,
            })

    # Sort for consideration
    bookings.sort(key=lambda b: (
        -b["priority"],
        1 if b["moved"] else 0,
        b["si"],
        b["sdate"],
    ))

    granted_by_room = {name: [] for name in room_names}
    for b in bookings:
        room = b["room"]
        gap = gap_of[room]
        blocker = None
        for g in granted_by_room.get(room, []):
            # clash if intervals with gap overlap
            if b["abs_start"] < g["abs_end"] + gap and g["abs_start"] < b["abs_end"] + gap:
                if blocker is None or g["abs_start"] < blocker["abs_start"]:
                    blocker = g
        if blocker is None:
            b["granted"] = True
            granted_by_room[room].append(b)
        else:
            b["granted"] = False
            b["blocked_by"] = blocker["series"]

    result_items = sorted(
        enumerate(bookings),
        key=lambda pair: (pair[1]["day"], pair[1]["start_min"], pair[1]["room"], pair[0]),
    )
    out = []
    for _, b in result_items:
        out.append({
            "date": b["day"].isoformat(),
            "start": f'{b["start_min"] // 60:02d}:{b["start_min"] % 60:02d}',
            "room": b["room"],
            "series": b["series"],
            "granted": b["granted"],
            "blocked_by": b["blocked_by"],
        })
    return out

from datetime import date, timedelta, datetime


def _parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_time(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _series_dates(ser, period_from, period_to):
    """Return the list of series dates (as date objects), in order, honoring
    first, stop, times. Only dates within [period_from, period_to] are
    needed for output, but 'times' counts from earliest date, so we generate
    from first."""
    first = _parse_date(ser["first"])
    stop = _parse_date(ser["stop"]) if ser.get("stop") else None
    times = ser.get("times")
    every = ser["every"]
    result = []

    def ok(d):
        if stop is not None and not (d < stop):
            return False
        if times is not None and len(result) >= times:
            return False
        return True

    if ser["repeat"] == "weekly":
        weekdays = sorted(ser["weekdays"])
        # Monday of the calendar week containing first
        week_start = first - timedelta(days=first.weekday())
        k = 0
        # iterate weeks; stop when clearly beyond period and times/stop limit reached
        while True:
            ws = week_start + timedelta(weeks=k * every)
            # Check if this week is beyond any limit
            if stop is not None and ws >= stop:
                break
            if times is not None and len(result) >= times:
                break
            if ws > period_to + timedelta(days=0) and times is None and stop is None:
                # Beyond the period entirely; no need to continue since
                # dates here only matter if within period (times counts
                # earlier dates, but we have to count them, so continue
                # only if times is set).
                break
            for wd in weekdays:
                d = ws + timedelta(days=wd - 1)
                if d < first:
                    continue
                if not ok(d):
                    break
                result.append(d)
            else:
                k += 1
                continue
            break
    else:
        # monthly
        y, m, dday = first.year, first.month, first.day
        step = 0
        while True:
            total = (first.month - 1) + step * every
            yy = first.year + total // 12
            mm = total % 12 + 1
            step += 1
            if yy > 2100:
                break
            # Check limit by month start
            month_start = date(yy, mm, 1)
            if stop is not None and month_start >= stop:
                break
            if times is not None and len(result) >= times:
                break
            if month_start > period_to and times is None and stop is None:
                break
            # day in month
            import calendar
            last = calendar.monthrange(yy, mm)[1]
            if dday > last:
                continue
            d = date(yy, mm, dday)
            if d < first:
                continue
            if not ok(d):
                break
            result.append(d)
    return result


def solve(data):
    p_from = _parse_date(data["from"])
    p_to = _parse_date(data["to"])
    closed = set(_parse_date(x) for x in data["closed"])
    rooms = data["rooms"]
    gap_of = {r["name"]: r["gap"] for r in rooms}
    room_names = [r["name"] for r in rooms]

    bookings = []  # dict entries
    order_counter = 0
    for si, ser in enumerate(data["series"]):
        dates = _series_dates(ser, p_from, p_to)
        skip = set(_parse_date(x) for x in ser.get("skip", []))
        moves = {}
        for mv in ser.get("moves", []):
            moves[_parse_date(mv["date"])] = (
                _parse_date(mv["to_date"]),
                _parse_time(mv["to_start"]),
            )
        start = _parse_time(ser["start"])
        minutes = ser["minutes"]
        for d in dates:
            if d in skip:
                continue
            moved = False
            if d in moves:
                nd, nst = moves[d]
                moved = True
            else:
                nd, nst = d, start
            if nd in closed or nd < p_from or nd > p_to:
                continue
            abs_start = datetime(nd.year, nd.month, nd.day) + timedelta(minutes=nst)
            s_min = (nd - date(2000, 1, 1)).days * 1440 + nst
            bookings.append({
                "date": nd,
                "start_min": nst,
                "s": s_min,
                "e": s_min + minutes,
                "room": ser["room"],
                "series": ser["id"],
                "priority": ser["priority"],
                "moved": moved,
                "si": si,
                "orig": d,
                "seq": order_counter,
            })
            order_counter += 1

    considered = sorted(
        bookings,
        key=lambda b: (-b["priority"], 1 if b["moved"] else 0, b["si"], b["orig"], b["seq"]),
    )

    granted_by_room = {r: [] for r in room_names}
    results = []
    for b in considered:
        room = b["room"]
        gap = gap_of[room]
        clash = None
        for g in granted_by_room[room]:
            # conflict if intervals with gap overlap
            if b["s"] < g["e"] + gap and g["s"] < b["e"] + gap:
                if clash is None or g["s"] < clash["s"]:
                    clash = g
        ok_flag = clash is None
        if ok_flag:
            granted_by_room[room].append(b)
        results.append({
            "date": b["date"],
            "start_min": b["start_min"],
            "room": room,
            "series": b["series"],
            "granted": ok_flag,
            "blocked_by": None if ok_flag else clash["series"],
        })

    results.sort(key=lambda r: (r["date"], r["start_min"], r["room"]))
    out = []
    for r in results:
        out.append({
            "date": r["date"].isoformat(),
            "start": f"{r['start_min'] // 60:02d}:{r['start_min'] % 60:02d}",
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })
    return out

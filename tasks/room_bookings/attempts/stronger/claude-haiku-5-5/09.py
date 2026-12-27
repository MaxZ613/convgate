from datetime import date, timedelta, datetime


def _parse_date(s):
    return date.fromisoformat(s)


def _time_to_min(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _min_to_time(m):
    return "%02d:%02d" % (m // 60, m % 60)


def _series_dates(ser, frm, to):
    """Return sorted list of series dates (as date objects) in the period-independent sense,
    honoring stop and times. Dates are generated from first onward."""
    first = _parse_date(ser["first"])
    stop = _parse_date(ser["stop"]) if ser.get("stop") else None
    times = ser.get("times")
    every = ser["every"]
    out = []

    def ok(d):
        if stop is not None and not (d < stop):
            return False
        return True

    if ser["repeat"] == "weekly":
        weekdays = sorted(ser["weekdays"])
        # calendar week containing first (Monday start)
        monday0 = first - timedelta(days=first.weekday())
        k = 0
        done = False
        # Safety bound: stop once beyond the period and stop/times satisfied
        while not done:
            wk_monday = monday0 + timedelta(weeks=every * k)
            for wd in weekdays:
                d = wk_monday + timedelta(days=wd - 1)
                if d < first:
                    continue
                if stop is not None and not (d < stop):
                    done = True
                    break
                out.append(d)
                if times is not None and len(out) >= times:
                    done = True
                    break
                if d > to and times is None:
                    # all further dates are beyond period; can stop only when
                    # no more dates can be in period
                    pass
            if done:
                break
            if wk_monday > to:
                break
            if stop is not None and wk_monday >= stop:
                break
            k += 1
            if k > 100000:
                break
    else:
        y, mth = first.year, first.month
        day = first.day
        i = 0
        while True:
            total = y * 12 + (mth - 1) + every * i
            yy, mm = divmod(total, 12)
            mm += 1
            try:
                d = date(yy, mm, day)
            except ValueError:
                d = None
            if d is not None:
                if stop is not None and not (d < stop):
                    break
                out.append(d)
                if times is not None and len(out) >= times:
                    break
            if d is None and False:
                pass
            if date(yy, mm, 1) > to and times is None:
                break
            if stop is not None and date(yy, mm, 1) >= stop:
                break
            i += 1
            if i > 100000:
                break
    # apply times limit (weekly loop may exceed) and stop
    if times is not None:
        out = out[:times]
    out = [d for d in out if ok(d)]
    out.sort()
    return out


def solve(data):
    frm = _parse_date(data["from"])
    to = _parse_date(data["to"])
    closed = set(_parse_date(x) for x in data.get("closed", []))
    gap = {r["name"]: r["gap"] for r in data["rooms"]}
    room_names = sorted(gap.keys())

    bookings = []  # dicts
    order_idx = 0
    for sidx, ser in enumerate(data["series"]):
        dates = _series_dates(ser, frm, to)
        skip = set(_parse_date(x) for x in ser.get("skip", []))
        moves = {}
        for mv in ser.get("moves", []):
            moves[_parse_date(mv["date"])] = mv
        base_start = _time_to_min(ser["start"])
        minutes = ser["minutes"]
        for d in dates:
            if d in skip:
                continue
            if d in moves:
                mv = moves[d]
                day = _parse_date(mv["to_date"])
                start = _time_to_min(mv["to_start"])
                moved = True
            else:
                day = d
                start = base_start
                moved = False
            if day in closed or day < frm or day > to:
                continue
            abs_start = datetime(day.year, day.month, day.day) + timedelta(minutes=start)
            s_abs = int((abs_start - datetime(2000, 1, 1)).total_seconds() // 60)
            bookings.append({
                "series": ser["id"],
                "room": ser["room"],
                "priority": ser["priority"],
                "moved": moved,
                "sidx": sidx,
                "sdate": d,
                "day": day,
                "start_min": start,
                "s": s_abs,
                "e": s_abs + minutes,
            })

    bookings.sort(key=lambda b: (
        -b["priority"],
        1 if b["moved"] else 0,
        b["sidx"],
        b["sdate"],
    ))

    granted_by_room = {r: [] for r in room_names}
    results = []
    for b in bookings:
        room = b["room"]
        g = gap[room]
        blockers = []
        for gb in granted_by_room[room]:
            # clash if intervals within gap
            if b["s"] < gb["e"] + g and gb["s"] < b["e"] + g:
                blockers.append(gb)
        granted = not blockers
        blocked_by = None
        if not granted:
            best = min(blockers, key=lambda x: (x["s"], x["sid_order"]))
            blocked_by = best["series"]
        entry = {
            "date": b["day"].isoformat(),
            "start": _min_to_time(b["start_min"]),
            "room": room,
            "series": b["series"],
            "granted": granted,
            "blocked_by": blocked_by,
        }
        results.append(entry)
        if granted:
            granted_by_room[room].append({
                "s": b["s"], "e": b["e"], "series": b["series"],
                "sid_order": len(granted_by_room[room]),
            })

    results.sort(key=lambda r: (r["date"], r["start"], r["room"]))
    return results

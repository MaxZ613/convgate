from datetime import date, timedelta, datetime


def _parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_time(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _fmt_time(mins):
    return "%02d:%02d" % (mins // 60, mins % 60)


def _fmt_date(d):
    return d.isoformat()


def _series_dates(s, period_from, period_to):
    """Return list of series dates (date objects) in order, respecting stop and times."""
    first = _parse_date(s["first"])
    stop = _parse_date(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    result = []

    if s["repeat"] == "weekly":
        weekdays = sorted(set(s["weekdays"]))
        # Monday of the calendar week containing first
        week_start = first - timedelta(days=first.weekday())
        k = 0
        # Upper bound on iterations: enough weeks to cover period and times
        limit_date = period_to
        while True:
            ws = week_start + timedelta(weeks=k * every)
            if ws > limit_date + timedelta(days=7):
                break
            for wd in weekdays:
                d = ws + timedelta(days=wd - 1)
                if d < first:
                    continue
                if stop is not None and d >= stop:
                    continue
                result.append(d)
                if times is not None and len(result) >= times:
                    return result
            k += 1
            if stop is not None and ws >= stop:
                break
            if k > 100000:
                break
    else:
        day = first.day
        y, m = first.year, first.month
        k = 0
        while True:
            # month index
            mi = (first.year * 12 + first.month - 1) + k * every
            y = mi // 12
            m = mi % 12 + 1
            first_of_month = date(y, m, 1)
            if first_of_month > period_to + timedelta(days=1):
                break
            # check day exists
            ok = True
            try:
                d = date(y, m, day)
            except ValueError:
                ok = False
            if ok and d >= first:
                if stop is not None and d >= stop:
                    break
                result.append(d)
                if times is not None and len(result) >= times:
                    return result
            k += 1
            if stop is not None and first_of_month >= stop:
                break
            if k > 100000:
                break
    return result


def solve(data):
    p_from = _parse_date(data["from"])
    p_to = _parse_date(data["to"])
    closed = set(_parse_date(c) for c in data.get("closed", []))
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    room_order = [r["name"] for r in data["rooms"]]

    bookings = []  # dicts
    for sidx, s in enumerate(data["series"]):
        dates = _series_dates(s, p_from, p_to)
        skip = set(_parse_date(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_parse_date(mv["date"])] = (_parse_date(mv["to_date"]), _parse_time(mv["to_start"]))
        start_default = _parse_time(s["start"])
        minutes = s["minutes"]
        for d in dates:
            if d in skip:
                continue
            moved = False
            if d in moves:
                nd, nstart = moves[d]
                moved = True
            else:
                nd, nstart = d, start_default
            if nd in closed or nd < p_from or nd > p_to:
                continue
            abs_start = nd.toordinal() * 1440 + nstart
            bookings.append({
                "series": s["id"],
                "room": s["room"],
                "priority": s["priority"],
                "moved": moved,
                "sidx": sidx,
                "orig": d,
                "date": nd,
                "start_min": nstart,
                "abs_start": abs_start,
                "abs_end": abs_start + minutes,
                "granted": False,
                "blocked_by": None,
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

    granted_by_room = {r: [] for r in rooms}  # list of booking indices

    for i in order:
        b = bookings[i]
        gap = rooms[b["room"]]
        clash_with = []
        for j in granted_by_room[b["room"]]:
            o = bookings[j]
            # clash if intervals within gap
            if b["abs_start"] < o["abs_end"] + gap and o["abs_start"] < b["abs_end"] + gap:
                clash_with.append(j)
        if clash_with:
            b["granted"] = False
            best = min(clash_with, key=lambda j: (bookings[j]["abs_start"], bookings[j]["series"]))
            b["blocked_by"] = bookings[best]["series"]
        else:
            b["granted"] = True
            b["blocked_by"] = None
            granted_by_room[b["room"]].append(i)

    out_items = []
    for idx, b in enumerate(bookings):
        out_items.append((b, idx))
    out_items.sort(key=lambda t: (
        t[0]["date"].toordinal(),
        t[0]["start_min"],
        room_order.index(t[0]["room"]),
        t[1],
    ))
    result = []
    for b, _ in out_items:
        result.append({
            "date": _fmt_date(b["date"]),
            "start": _fmt_time(b["start_min"]),
            "room": b["room"],
            "series": b["series"],
            "granted": b["granted"],
            "blocked_by": b["blocked_by"],
        })
    return result

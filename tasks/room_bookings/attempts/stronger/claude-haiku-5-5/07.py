from datetime import date, timedelta, datetime


def _parse_date(s):
    return date.fromisoformat(s)


def _parse_time(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _fmt_time(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _series_dates(s):
    """Generate the dates of a series in order (possibly bounded by times/stop)."""
    first = _parse_date(s["first"])
    stop = _parse_date(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    out = []

    def accept(d):
        if stop is not None and d >= stop:
            return False
        if times is not None and len(out) >= times:
            return False
        out.append(d)
        return True

    if s["repeat"] == "weekly":
        weekdays = sorted(s["weekdays"])
        monday0 = first - timedelta(days=first.weekday())
        week = 0
        done = False
        # guard: stop by stop date or times
        while not done:
            wk_start = monday0 + timedelta(weeks=week * every)
            if stop is not None and wk_start >= stop:
                break
            for wd in weekdays:
                d = wk_start + timedelta(days=wd - 1)
                if d < first:
                    continue
                if stop is not None and d >= stop:
                    done = True
                    break
                if not accept(d):
                    done = True
                    break
            if times is not None and len(out) >= times:
                break
            week += 1
            if week > 100000:
                break
    else:
        y, m = first.year, first.month
        day = first.day
        k = 0
        while True:
            try:
                d = date(y, m, day)
            except ValueError:
                d = None
            if d is not None:
                if stop is not None and d >= stop:
                    break
                if times is not None and len(out) >= times:
                    break
                if d >= first:
                    out.append(d)
            # advance month
            k += every
            total = first.month - 1 + k
            y = first.year + total // 12
            m = total % 12 + 1
            if y > 2200:
                break
            if stop is None and times is None:
                # unreachable in practice; limited by period below
                pass
            if stop is not None and date(y, m, 1) >= stop:
                break
            if times is not None and len(out) >= times:
                break
    return out


def solve(data):
    period_from = _parse_date(data["from"])
    period_to = _parse_date(data["to"])
    closed = {_parse_date(c) for c in data.get("closed", [])}
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}

    bookings = []  # dict entries
    for idx, s in enumerate(data["series"]):
        dates = _series_dates(s)
        skip = {_parse_date(x) for x in s.get("skip", [])}
        moves = {}
        for mv in s.get("moves", []):
            moves[_parse_date(mv["date"])] = (
                _parse_date(mv["to_date"]),
                _parse_time(mv["to_start"]),
            )
        base_start = _parse_time(s["start"])
        minutes = s["minutes"]
        for d in dates:
            if d in skip:
                continue
            moved = False
            if d in moves:
                bday, bstart = moves[d]
                moved = True
            else:
                bday, bstart = d, base_start
            if bday in closed:
                continue
            if bday < period_from or bday > period_to:
                continue
            abs_start = datetime(bday.year, bday.month, bday.day) + timedelta(minutes=bstart)
            bookings.append({
                "date": bday,
                "start_min": bstart,
                "abs_start": abs_start,
                "abs_end": abs_start + timedelta(minutes=minutes),
                "room": s["room"],
                "series": s["id"],
                "priority": s["priority"],
                "moved": moved,
                "series_idx": idx,
                "orig_date": d,
                "granted": False,
                "blocked_by": None,
            })

    order = sorted(
        range(len(bookings)),
        key=lambda i: (
            -bookings[i]["priority"],
            1 if bookings[i]["moved"] else 0,
            bookings[i]["series_idx"],
            bookings[i]["orig_date"],
        ),
    )

    granted_by_room = {}
    for i in order:
        b = bookings[i]
        gap = rooms.get(b["room"], 0)
        gap_td = timedelta(minutes=gap)
        blocker = None
        for g in granted_by_room.get(b["room"], []):
            # clash if overlap or less than gap between
            if b["abs_start"] < g["abs_end"] + gap_td and g["abs_start"] < b["abs_end"] + gap_td:
                if blocker is None or g["abs_start"] < blocker["abs_start"]:
                    blocker = g
        if blocker is None:
            b["granted"] = True
            granted_by_room.setdefault(b["room"], []).append(b)
        else:
            b["granted"] = False
            b["blocked_by"] = blocker["series"]

    bookings.sort(key=lambda b: (b["date"], b["start_min"], b["room"]))
    result = []
    for b in bookings:
        result.append({
            "date": b["date"].isoformat(),
            "start": _fmt_time(b["start_min"]),
            "room": b["room"],
            "series": b["series"],
            "granted": b["granted"],
            "blocked_by": b["blocked_by"],
        })
    return result

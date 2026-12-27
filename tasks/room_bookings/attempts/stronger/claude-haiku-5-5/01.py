from datetime import date, timedelta, datetime


def _parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _parse_time(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _fmt_time(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _series_dates(s):
    """Return list of series dates (as date objects), in order, honoring stop/times."""
    first = _parse_date(s["first"])
    stop = _parse_date(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    result = []

    def accept(d):
        if stop is not None and d >= stop:
            return False
        if times is not None and len(result) >= times:
            return False
        return True

    if s["repeat"] == "weekly":
        weekdays = sorted(s["weekdays"])
        # Monday of the calendar week containing first
        week_start = first - timedelta(days=first.weekday())
        k = 0
        done = False
        # Safety bound: at most a few thousand weeks needed
        while not done:
            ws = week_start + timedelta(weeks=k * every)
            # stop if past stop entirely
            if stop is not None and ws >= stop and k > 0:
                break
            for wd in weekdays:
                d = ws + timedelta(days=wd - 1)
                if d < first:
                    continue
                if stop is not None and d >= stop:
                    done = True
                    break
                if times is not None and len(result) >= times:
                    done = True
                    break
                result.append(d)
            if times is not None and len(result) >= times:
                break
            k += 1
            if k > 100000:
                break
    else:
        # monthly
        day = first.day
        y, m = first.year, first.month
        steps = 0
        while True:
            # compute candidate month
            mm = first.month - 1 + steps * every
            yy = first.year + mm // 12
            mo = mm % 12 + 1
            steps += 1
            if stop is not None:
                # check if first day of this month already past stop
                if date(yy, mo, 1) >= stop:
                    break
            if times is not None and len(result) >= times:
                break
            # find day
            try:
                d = date(yy, mo, day)
            except ValueError:
                d = None
            if d is not None and d >= first:
                if stop is not None and d >= stop:
                    break
                if times is not None and len(result) >= times:
                    break
                result.append(d)
            if steps > 100000:
                break
    return result


def solve(data):
    period_from = _parse_date(data["from"])
    period_to = _parse_date(data["to"])
    closed = set(_parse_date(x) for x in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    room_order = [r["name"] for r in data["rooms"]]

    bookings = []  # dicts
    for idx, s in enumerate(data["series"]):
        dates = _series_dates(s)
        skip = set(_parse_date(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_parse_date(mv["date"])] = (
                _parse_date(mv["to_date"]),
                _parse_time(mv["to_start"]),
            )
        start_m = _parse_time(s["start"])
        minutes = s["minutes"]
        for orig in dates:
            if orig in skip:
                continue
            moved = False
            if orig in moves:
                day, st = moves[orig]
                moved = True
            else:
                day, st = orig, start_m
            if day in closed or day < period_from or day > period_to:
                continue
            abs_start = datetime(day.year, day.month, day.day) + timedelta(minutes=st)
            abs_start_min = int((abs_start - datetime(2000, 1, 1)).total_seconds() // 60)
            bookings.append({
                "day": day,
                "start_min": abs_start_min,
                "start_tod": st,
                "end_min": abs_start_min + minutes,
                "room": s["room"],
                "series": s["id"],
                "priority": s["priority"],
                "moved": moved,
                "series_idx": idx,
                "orig": orig,
            })

    # Consideration order
    bookings.sort(key=lambda b: (
        -b["priority"],
        1 if b["moved"] else 0,
        b["series_idx"],
        b["orig"],
    ))

    granted_by_room = {r: [] for r in room_order}  # list of granted bookings
    results = []
    for b in bookings:
        gap = rooms[b["room"]]
        clash = None
        for g in granted_by_room[b["room"]]:
            # conflict if intervals with gap overlap
            if b["start_min"] < g["end_min"] + gap and g["start_min"] < b["end_min"] + gap:
                if clash is None or g["start_min"] < clash["start_min"]:
                    clash = g
        granted = clash is None
        if granted:
            granted_by_room[b["room"]].append(b)
        results.append({
            "date": b["day"],
            "start": b["start_tod"],
            "room": b["room"],
            "series": b["series"],
            "granted": granted,
            "blocked_by": None if granted else clash["series"],
        })

    room_rank = {r: i for i, r in enumerate(room_order)}
    results.sort(key=lambda e: (e["date"], e["start"], e["room"]))
    return [
        {
            "date": e["date"].isoformat(),
            "start": _fmt_time(e["start"]),
            "room": e["room"],
            "series": e["series"],
            "granted": e["granted"],
            "blocked_by": e["blocked_by"],
        }
        for e in results
    ]

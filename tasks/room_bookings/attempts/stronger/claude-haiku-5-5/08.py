from datetime import date, timedelta, datetime


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _t(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _series_dates(s, start_limit, end_limit):
    """Return the ordered list of series dates (date objects), bounded by times, stop."""
    first = _d(s["first"])
    stop = _d(s["stop"]) if s.get("stop") else None
    times = s.get("times")
    every = s["every"]
    out = []

    def accept(d):
        if stop is not None and d >= stop:
            return False
        if times is not None and len(out) >= times:
            return False
        return True

    if s["repeat"] == "weekly":
        wd = set(s["weekdays"])
        # Monday of the week containing first
        week0 = first - timedelta(days=first.weekday())
        week = week0
        # Iterate weeks until limits are reached
        limit_date = end_limit
        done = False
        while not done:
            for k in range(7):
                d = week + timedelta(days=k)
                if d < first:
                    continue
                if d.isoweekday() not in wd:
                    continue
                if d > limit_date:
                    done = True
                    break
                if not accept(d):
                    done = True
                    break
                out.append(d)
            if done:
                break
            week = week + timedelta(weeks=every)
            if week > limit_date:
                break
    else:
        day = first.day
        y, m = first.year, first.month
        limit_date = end_limit
        done = False
        while not done:
            try:
                d = date(y, m, day)
            except ValueError:
                d = None
            if d is not None and d >= first:
                if d > limit_date:
                    break
                if not accept(d):
                    break
                out.append(d)
            # advance by every months
            m += every
            while m > 12:
                m -= 12
                y += 1
            if date(y, m, 1) > limit_date:
                break
    return out


def solve(data):
    p_from = _d(data["from"])
    p_to = _d(data["to"])
    closed = set(_d(x) for x in data["closed"])
    rooms = {r["name"]: r["gap"] for r in data["rooms"]}
    series_list = data["series"]

    # Generate bookings: (sort_key, room, series_id, day, start_min, end_min, moved, priority)
    bookings = []
    horizon_end = p_to + timedelta(days=4000)  # generous, stop/times will bound
    for idx, s in enumerate(series_list):
        dates = _series_dates(s, p_from, p_to + timedelta(days=366 * 3))
        skip = set(_d(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_d(mv["date"])] = (_d(mv["to_date"]), _t(mv["to_start"]))
        base_start = _t(s["start"])
        minutes = s["minutes"]
        for sd in dates:
            if sd in skip:
                continue
            if sd in moves:
                day, st = moves[sd]
                moved = True
            else:
                day, st = sd, base_start
                moved = False
            if day in closed or day < p_from or day > p_to:
                continue
            bookings.append({
                "idx": idx,
                "series": s["id"],
                "room": s["room"],
                "priority": s["priority"],
                "moved": moved,
                "sdate": sd,
                "day": day,
                "start": st,
                "end": st + minutes,
                "gap": rooms[s["room"]],
            })

    # Sort for consideration
    bookings.sort(key=lambda b: (
        -b["priority"],
        1 if b["moved"] else 0,
        b["idx"],
        b["sdate"],
    ))

    # Absolute minute timeline
    def absmin(day, minute):
        return (day - p_from).days * 1440 + minute

    granted_by_room = {}  # room -> list of (abs_start, abs_end, series)
    results = []
    for b in bookings:
        a_s = absmin(b["day"], b["start"])
        a_e = a_s + (b["end"] - b["start"])
        gap = b["gap"]
        blocker = None
        blocker_start = None
        for (gs, ge, gsid) in granted_by_room.get(b["room"], []):
            # clash if intervals expanded by gap overlap
            if a_s < ge + gap and gs < a_e + gap:
                if blocker is None or gs < blocker_start or (gs == blocker_start and gsid < blocker):
                    blocker = gsid
                    blocker_start = gs
        granted = blocker is None
        if granted:
            granted_by_room.setdefault(b["room"], []).append((a_s, a_e, b["series"]))
        results.append({
            "date": b["day"],
            "start": b["start"],
            "room": b["room"],
            "series": b["series"],
            "granted": granted,
            "blocked_by": None if granted else blocker,
        })

    results.sort(key=lambda r: (r["date"], r["start"], r["room"]))

    out = []
    for r in results:
        h, m = divmod(r["start"], 60)
        out.append({
            "date": r["date"].isoformat(),
            "start": f"{h:02d}:{m:02d}",
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })
    return out

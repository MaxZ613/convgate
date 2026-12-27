from datetime import date, timedelta, time as dtime, datetime


def _d(s):
    return date.fromisoformat(s)


def _t(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _tstr(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _week_start(d):
    return d - timedelta(days=d.weekday())


def _series_dates(s):
    """Return the ordered list of series dates (as date objects), ignoring period bounds
    but honoring stop and times."""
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
        wds = sorted(s["weekdays"])
        base = _week_start(first)
        k = 0
        done = False
        # Safety bound on iterations: stop/times guarantee termination for finite
        # ends; if neither exists we cap by the period length (handled by caller
        # via a horizon). We generate up to a generous horizon.
        horizon_weeks = 200 * 12 + 60 if times is not None else 2000
        while not done and k <= horizon_weeks:
            ws = base + timedelta(weeks=k * every)
            for wd in wds:
                d = ws + timedelta(days=wd - 1)
                if d < first:
                    continue
                if stop is not None and d >= stop:
                    done = True
                    break
                if times is not None and len(out) >= times:
                    done = True
                    break
                out.append(d)
            if stop is not None and ws > stop + timedelta(days=7):
                break
            k += 1
    else:
        y, m = first.year, first.month
        day = first.day
        k = 0
        horizon = 2000
        while k <= horizon:
            total = y * 12 + (m - 1) + k * every
            yy, mm = divmod(total, 12)
            mm += 1
            if yy > 2100:
                break
            try:
                d = date(yy, mm, day)
            except ValueError:
                d = None
            if d is not None:
                if stop is not None and d >= stop:
                    break
                if times is not None and len(out) >= times:
                    break
                out.append(d)
            if stop is not None and date(yy, mm, 1) > stop:
                break
            if times is not None and len(out) >= times:
                break
            k += 1
    return out


def solve(data):
    start_p = _d(data["from"])
    end_p = _d(data["to"])
    closed = set(_d(x) for x in data.get("closed", []))
    gap_of = {r["name"]: r["gap"] for r in data["rooms"]}
    room_names = sorted(gap_of)

    def in_period(d):
        return start_p <= d <= end_p and d not in closed

    bookings = []  # dicts
    for idx, s in enumerate(data["series"]):
        skip = set(_d(x) for x in s.get("skip", []))
        moves = {}
        for mv in s.get("moves", []):
            moves[_d(mv["date"])] = (_d(mv["to_date"]), _t(mv["to_start"]))
        base_start = _t(s["start"])
        minutes = s["minutes"]
        for dt in _series_dates(s):
            if dt in skip:
                continue
            if dt in moves:
                nd, nst = moves[dt]
                moved = True
            else:
                nd, nst = dt, base_start
                moved = False
            if not in_period(nd):
                continue
            bookings.append({
                "series": s["id"],
                "room": s["room"],
                "priority": s["priority"],
                "moved": moved,
                "idx": idx,
                "orig": dt,
                "date": nd,
                "start": nst,  # minutes from midnight of nd
                "end": nst + minutes,  # may exceed 1440
                "gap": gap_of.get(s["room"], 0),
            })

    # Absolute time in minutes from an epoch for overlap checks
    def abs_start(b):
        return b["date"].toordinal() * 1440 + b["start"]

    for b in bookings:
        b["a0"] = abs_start(b)
        b["a1"] = b["a0"] + (b["end"] - b["start"])

    order = sorted(
        bookings,
        key=lambda b: (-b["priority"], 1 if b["moved"] else 0, b["idx"], b["orig"]),
    )

    granted_by_room = {}
    result = []
    for b in order:
        g = b["gap"]
        blocker = None
        blocker_start = None
        for o in granted_by_room.get(b["room"], []):
            # clash if intervals expanded by gap overlap
            if b["a0"] < o["a1"] + g and o["a0"] < b["a1"] + g:
                if blocker is None or o["a0"] < blocker_start:
                    blocker = o
                    blocker_start = o["a0"]
        granted = blocker is None
        if granted:
            granted_by_room.setdefault(b["room"], []).append(b)
        result.append({
            "date": b["date"],
            "start": b["start"],
            "room": b["room"],
            "series": b["series"],
            "granted": granted,
            "blocked_by": None if granted else blocker["series"],
        })

    result.sort(key=lambda r: (r["date"].toordinal(), r["start"], r["room"]))
    out = []
    for r in result:
        out.append({
            "date": r["date"].isoformat(),
            "start": _tstr(r["start"]),
            "room": r["room"],
            "series": r["series"],
            "granted": r["granted"],
            "blocked_by": r["blocked_by"],
        })
    return out

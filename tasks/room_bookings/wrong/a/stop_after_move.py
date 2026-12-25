"""Wrong: a booking that is moved to `stop` or later is dropped."""

from datetime import date, datetime, timedelta

DAY = timedelta(days=1)


def monday_of(day):
    return day - timedelta(days=day.weekday())


def fits(series, first, day):
    if series["repeat"] == "weekly":
        weeks = (monday_of(day) - monday_of(first)).days // 7
        return weeks % series["every"] == 0 and day.isoweekday() in series["weekdays"]
    months = (day.year - first.year) * 12 + day.month - first.month
    return day.day == first.day and months % series["every"] == 0


def series_dates(series, horizon):
    first = date.fromisoformat(series["first"])
    if series["stop"] is not None:
        horizon = min(horizon, date.fromisoformat(series["stop"]) - DAY)
    dates = []
    day = first
    while day <= horizon and (series["times"] is None or len(dates) < series["times"]):
        if fits(series, first, day):
            dates.append(day)
        day += DAY
    return dates


def solve(data):
    closed = set(data["closed"])
    gaps = {room["name"]: timedelta(minutes=room["gap"]) for room in data["rooms"]}

    candidates = []
    for place, series in enumerate(data["series"]):
        moves = {m["date"]: m for m in series["moves"]}
        horizon = date.fromisoformat(max([data["to"], *moves]))
        for day in series_dates(series, horizon):
            name = day.isoformat()
            if name in series["skip"]:
                continue
            held_on, start = name, series["start"]
            if name in moves:
                held_on, start = moves[name]["to_date"], moves[name]["to_start"]
            if series["stop"] is not None and held_on >= series["stop"]:
                continue
            if held_on in closed or not data["from"] <= held_on <= data["to"]:
                continue
            begin = datetime.fromisoformat(f"{held_on}T{start}")
            end = begin + timedelta(minutes=series["minutes"])
            rank = (-series["priority"], name in moves, place, name)
            candidates.append((rank, series, begin, end))
    candidates.sort(key=lambda c: c[0])

    granted = []
    output = []
    for _, series, begin, end in candidates:
        room = series["room"]
        gap = gaps[room]
        clashes = [g for g in granted if g[2] == room and begin < g[1] + gap and g[0] < end + gap]
        if not clashes:
            granted.append((begin, end, room, series["id"]))
        output.append(
            {
                "date": begin.date().isoformat(),
                "start": begin.strftime("%H:%M"),
                "room": room,
                "series": series["id"],
                "granted": not clashes,
                "blocked_by": min(clashes)[3] if clashes else None,
            }
        )
    output.sort(key=lambda b: (b["date"], b["start"], b["room"]))
    return output

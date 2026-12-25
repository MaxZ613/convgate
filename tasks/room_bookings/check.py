"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import date, datetime, timedelta


def _dates(series, last):
    """The dates of a series up to `last`, earliest first, skipped ones included."""
    first = date.fromisoformat(series["first"])
    stop = date.fromisoformat(series["stop"]) if series["stop"] else last + timedelta(days=1)
    monday = first - timedelta(days=first.weekday())
    found, day = [], first
    while day <= last and day < stop:
        if series["repeat"] == "weekly":
            hit = day.isoweekday() in series["weekdays"] and (day - monday).days // 7 % series["every"] == 0
        else:
            months = (day.year - first.year) * 12 + day.month - first.month
            hit = day.day == first.day and months % series["every"] == 0
        if hit:
            found.append(day.isoformat())
        day += timedelta(days=1)
    return found if series["times"] is None else found[: series["times"]]


def _bookings(data):
    """The bookings that take place, in the order in which they are considered."""
    everything = [data["to"]] + [move["date"] for series in data["series"] for move in series["moves"]]
    last = date.fromisoformat(max(everything))
    found = []
    for place, series in enumerate(data["series"]):
        moves = {move["date"]: move for move in series["moves"]}
        for original in _dates(series, last):
            if original in series["skip"]:
                continue
            move = moves.get(original)
            day, start = (move["to_date"], move["to_start"]) if move else (original, series["start"])
            if not data["from"] <= day <= data["to"] or day in data["closed"]:
                continue
            begin = datetime.fromisoformat(f"{day}T{start}")
            found.append({
                "key": (-series["priority"], move is not None, place, original),
                "begin": begin, "end": begin + timedelta(minutes=series["minutes"]),
                "row": {"date": day, "start": start, "room": series["room"], "series": series["id"]},
            })
    return sorted(found, key=lambda booking: booking["key"])


def reference(data):
    gaps = {room["name"]: timedelta(minutes=room["gap"]) for room in data["rooms"]}
    granted = {name: [] for name in gaps}
    rows = []
    for booking in _bookings(data):
        room = booking["row"]["room"]
        blockers = [
            other for other in granted[room]
            if booking["begin"] < other["end"] + gaps[room] and other["begin"] < booking["end"] + gaps[room]
        ]
        if not blockers:
            granted[room].append(booking)
        blocker = min(blockers, key=lambda other: other["begin"])["row"]["series"] if blockers else None
        rows.append(booking["row"] | {"granted": not blockers, "blocked_by": blocker})
    return sorted(rows, key=lambda row: (row["date"], row["start"], row["room"]))


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} entries"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"entry {i}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"entry {i}: {key} is not {want[key]}"
    return None

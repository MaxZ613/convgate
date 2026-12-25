"""Wrong: of several clashing bookings, the one that was granted first is named, not the one that starts earliest."""
from datetime import date


def number(text):
    return date.fromisoformat(text).toordinal()


def minute(text):
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def series_days(series, last):
    """Day numbers of the series' dates, up to `last`."""
    first = date.fromisoformat(series["first"])
    begin = first.toordinal()
    if series["stop"] is not None:
        last = min(last, number(series["stop"]) - 1)
    days = []
    if series["repeat"] == "weekly":
        week = begin - (begin - 1) % 7  # day number 1 was a Monday
        while week <= last:
            days += [week + weekday - 1 for weekday in sorted(series["weekdays"])]
            week += 7 * series["every"]
    else:
        year, month = first.year, first.month
        while date(year, month, 1).toordinal() <= last:
            try:
                days.append(date(year, month, first.day).toordinal())
            except ValueError:
                pass  # this month has no such day
            month += series["every"]
            year, month = year + (month - 1) // 12, (month - 1) % 12 + 1
            if year > 2100:
                break
    days = [day for day in days if begin <= day <= last]
    return days[: series["times"]]


def solve(data):
    period = range(number(data["from"]), number(data["to"]) + 1)
    closed = {number(day) for day in data["closed"]}
    candidates = []
    for place, series in enumerate(data["series"]):
        skip = {number(day) for day in series["skip"]}
        moves = {number(move["date"]): (number(move["to_date"]), move["to_start"]) for move in series["moves"]}
        for original in series_days(series, max([period[-1], *moves])):
            day, start = moves.get(original, (original, series["start"]))
            if original not in skip and day in period and day not in closed:
                order = (-series["priority"], original in moves, place, original)
                candidates.append((order, day * 1440 + minute(start), start, series))
    candidates.sort(key=lambda candidate: candidate[0])

    gaps = {room["name"]: room["gap"] for room in data["rooms"]}
    calendars = {name: [] for name in gaps}  # (begin, end, series id) of granted bookings
    rows = []
    for turn, (_, begin, start, series) in enumerate(candidates):
        calendar, gap = calendars[series["room"]], gaps[series["room"]]
        end = begin + series["minutes"]
        blocker = None
        for other_begin, other_end, name in calendar:
            if other_begin < end + gap and begin < other_end + gap:
                blocker = name
                break
        else:
            calendar.append((begin, end, series["id"]))
        rows.append((begin, series["room"], turn, {
            "date": date.fromordinal(begin // 1440).isoformat(), "start": start, "room": series["room"],
            "series": series["id"], "granted": blocker is None, "blocked_by": blocker,
        }))
    rows.sort(key=lambda row: row[:3])
    return [row[3] for row in rows]

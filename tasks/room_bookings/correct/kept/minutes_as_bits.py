"""Hold the taken minutes of each room as the bits of one integer, and look for a clash with a bitwise and."""

import calendar
from datetime import date, timedelta


def monthly_dates(first, every, limit):
    year, month, day = map(int, first.split("-"))
    dates = []
    while (name := f"{year:04}-{month:02}-{day:02}") <= limit:
        if day <= calendar.monthrange(year, month)[1]:
            dates.append(name)
        carry, month = divmod(month - 1 + every, 12)
        year, month = year + carry, month + 1
    return dates


def weekly_dates(first, every, weekdays, limit):
    start = date.fromisoformat(first)
    dates = []
    for weekday in weekdays:
        day = start + timedelta(days=weekday - start.isoweekday())
        while day.isoformat() <= limit:
            dates.append(day.isoformat())
            day += timedelta(weeks=every)
    return sorted(d for d in dates if d >= first)


def dates_of(series, limit):
    if series["repeat"] == "monthly":
        dates = monthly_dates(series["first"], series["every"], limit)
    else:
        dates = weekly_dates(series["first"], series["every"], series["weekdays"], limit)
    if series["stop"] is not None:
        dates = [d for d in dates if d < series["stop"]]
    return dates if series["times"] is None else dates[: series["times"]]


def minutes_of(clock):
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


class Room:
    """Minutes are counted from the start of the day before the period, so that a gap never reaches below 0."""

    def __init__(self, gap):
        self.gap = gap
        self.taken = 0  # bit n is set if minute n belongs to a granted booking
        self.owners = {}  # first minute of a granted booking -> id of its series

    def clash(self, start, length):
        common = self.taken & (((1 << (length + 2 * self.gap)) - 1) << (start - self.gap))
        if not common:
            return None
        lowest = (common & -common).bit_length() - 1
        return self.owners[max(first for first in self.owners if first <= lowest)]

    def grant(self, start, length, owner):
        self.taken |= ((1 << length) - 1) << start
        self.owners[start] = owner


def solve(data):
    plain, moved = [], []
    for series in data["series"]:
        targets = {m["date"]: (m["to_date"], m["to_start"]) for m in series["moves"]}
        for day in dates_of(series, max([data["to"], *targets])):
            if day in series["skip"]:
                continue
            if day in targets:
                moved.append((series, *targets[day]))
            else:
                plain.append((series, day, series["start"]))

    # Both lists are in the order of the series and their dates already, and sorting is stable.
    queue = sorted(plain + moved, key=lambda b: b[0]["priority"], reverse=True)

    rooms = {room["name"]: Room(room["gap"]) for room in data["rooms"]}
    day_zero = date.fromisoformat(data["from"]) - timedelta(days=1)
    result = []
    for series, day, clock in queue:
        if day < data["from"] or day > data["to"] or day in data["closed"]:
            continue
        room = rooms[series["room"]]
        start = (date.fromisoformat(day) - day_zero).days * 1440 + minutes_of(clock)
        blocker = room.clash(start, series["minutes"])
        if blocker is None:
            room.grant(start, series["minutes"], series["id"])
        result.append(
            {
                "date": day,
                "start": clock,
                "room": series["room"],
                "series": series["id"],
                "granted": blocker is None,
                "blocked_by": blocker,
            }
        )
    return sorted(result, key=lambda b: (b["date"], b["start"], b["room"]))

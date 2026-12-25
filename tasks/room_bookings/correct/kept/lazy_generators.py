"""Endless generators of series dates, cut off with itertools, feeding a Booking tuple per occurrence."""

from datetime import date, datetime, time, timedelta
from itertools import count, islice, takewhile
from typing import NamedTuple


class Booking(NamedTuple):
    urgency: int
    moved: bool
    place: int
    series_date: date
    room: str
    id: str
    begin: datetime
    length: timedelta

    @property
    def end(self):
        return self.begin + self.length


def weekly(first, every, weekdays):
    week = first - timedelta(days=first.isoweekday())  # the Sunday before
    while True:
        for number in sorted(weekdays):
            day = week + timedelta(days=number)
            if day >= first:
                yield day
        week += timedelta(weeks=every)


def monthly(first, every):
    for month in count(first.month - 1, every):
        try:
            yield first.replace(year=first.year + month // 12, month=month % 12 + 1)
        except ValueError:
            pass


def occurrences(series, last_needed):
    first = date.fromisoformat(series["first"])
    if series["repeat"] == "weekly":
        days = weekly(first, series["every"], series["weekdays"])
    else:
        days = monthly(first, series["every"])
    if series["stop"]:
        stop = date.fromisoformat(series["stop"])
        days = takewhile(lambda d: d < stop, days)
    return takewhile(lambda d: d <= last_needed, islice(days, series["times"]))


def bookings_of(place, series, last_day):
    moves = {
        date.fromisoformat(m["date"]): datetime.combine(
            date.fromisoformat(m["to_date"]), time.fromisoformat(m["to_start"])
        )
        for m in series["moves"]
    }
    skipped = {date.fromisoformat(d) for d in series["skip"]}
    usual = time.fromisoformat(series["start"])
    for day in occurrences(series, max(last_day, *moves) if moves else last_day):
        if day not in skipped:
            yield Booking(
                -series["priority"],
                day in moves,
                place,
                day,
                series["room"],
                series["id"],
                moves.get(day) or datetime.combine(day, usual),
                timedelta(minutes=series["minutes"]),
            )


def solve(data):
    first_day, last_day = date.fromisoformat(data["from"]), date.fromisoformat(data["to"])
    closed = {date.fromisoformat(d) for d in data["closed"]}
    gap = {r["name"]: timedelta(minutes=r["gap"]) for r in data["rooms"]}
    granted = {r["name"]: [] for r in data["rooms"]}

    considered = sorted(
        b
        for place, series in enumerate(data["series"])
        for b in bookings_of(place, series, last_day)
        if first_day <= b.begin.date() <= last_day and b.begin.date() not in closed
    )
    blockers = []
    for booking in considered:
        def free_of(other):
            pause = gap[booking.room]
            return other.end + pause <= booking.begin or booking.end + pause <= other.begin

        in_the_way = [g for g in granted[booking.room] if not free_of(g)]
        blockers.append(min(in_the_way, key=lambda g: g.begin).id if in_the_way else None)
        if not in_the_way:
            granted[booking.room].append(booking)

    order = sorted(range(len(considered)), key=lambda i: (considered[i].begin, considered[i].room, i))
    return [
        {
            "date": str(considered[i].begin.date()),
            "start": considered[i].begin.time().isoformat("minutes"),
            "room": considered[i].room,
            "series": considered[i].id,
            "granted": blockers[i] is None,
            "blocked_by": blockers[i],
        }
        for i in order
    ]

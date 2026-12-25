"""Works out by division which departures fall in the window and merges the trips' lazy streams."""
import heapq
from collections import Counter
from datetime import date, timedelta


def to_minutes(text):
    hours, _, minutes = text.partition(":")
    return 60 * int(hours) + int(minutes)


def to_clock(minutes):
    hours, minutes = divmod(minutes % (24 * 60), 60)
    return "%02d:%02d" % (hours, minutes)


def running_days(calendar, days, holidays, exceptions):
    """Those of the given days on which the calendar runs."""
    chosen = set()
    for day in days:
        weekday = "sun" if str(day) in holidays else day.strftime("%w")
        weekday = {"0": "sun", "1": "mon", "2": "tue", "3": "wed", "4": "thu", "5": "fri", "6": "sat"}.get(weekday, weekday)
        if weekday in calendar["weekdays"] and calendar["from"] <= str(day) <= calendar["to"]:
            chosen.add(day)
    for item in exceptions:
        if item["calendar"] == calendar["id"]:
            day = date.fromisoformat(item["day"])
            if item["runs"] and day in days:
                chosen.add(day)
            elif not item["runs"]:
                chosen.discard(day)
    return chosen


def stream(trip, day, midnight, delay, within):
    """Departures on the board in order; times are minutes after now, and midnight starts the service day."""
    late = max(0, delay or 0)
    first, last = midnight + to_minutes(trip["first"]), midnight + to_minutes(trip["last"])
    # The smallest number of steps after which the bus leaves later than now.
    steps = max(0, (0 - late - first) // trip["every"] + 1)
    for planned in range(first + steps * trip["every"], min(last, within - late) + 1, trip["every"]):
        yield planned, trip["line"], trip["id"], str(day), None if delay is None else planned + late


def solve(data):
    today = date.fromisoformat(data["now"].split()[0])
    now = to_minutes(data["now"].split()[1])
    days = [today + timedelta(days=n) for n in (-1, 0, 1)]
    delays = {(item["trip"], item["day"]): item["delay"] for item in data["updates"]}
    service = {c["id"]: running_days(c, days, data["holidays"], data["exceptions"]) for c in data["calendars"]}

    streams = []
    for trip in data["trips"]:
        for day in service[trip["calendar"]]:
            midnight = (day - today).days * 24 * 60 - now
            delay = delays.get((trip["id"], str(day)), 0)
            streams.append(stream(trip, day, midnight, delay, data["within"]))

    room = Counter({trip["line"]: data["per_line"] for trip in data["trips"]})
    board = []
    for planned, line, trip, day, expected in heapq.merge(*streams, key=lambda item: item[:4]):
        if expected is None or room[line] > 0:
            room[line] -= expected is not None
            board.append({"line": line, "trip": trip, "day": day, "planned": to_clock(planned + now),
                          "expected": None if expected is None else to_clock(expected + now)})
    return board

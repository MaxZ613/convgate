"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Works with real moments, and decides about each departure by looking it up in the definitions, one at a time.
"""
import json
from datetime import datetime, timedelta


def _runs(data, name, day):
    for exception in data["exceptions"]:
        if exception["calendar"] == name and exception["day"] == f"{day:%Y-%m-%d}":
            return exception["runs"]
    calendar = next(c for c in data["calendars"] if c["id"] == name)
    if day < datetime.fromisoformat(calendar["from"]) or day > datetime.fromisoformat(calendar["to"]):
        return False
    if any(datetime.fromisoformat(holiday) == day for holiday in data["holidays"]):
        return "sun" in calendar["weekdays"]
    return "sun mon tue wed thu fri sat".split()[int(f"{day:%w}")] in calendar["weekdays"]


def _span(service_time):
    hours, minutes = service_time.split(":")
    return timedelta(hours=int(hours), minutes=int(minutes))


def _departures(data):
    """(planned, expected or None, line, trip, day) of every departure of the days around now, in any order."""
    midnight = datetime.fromisoformat(data["now"][:10])
    for day in (midnight + timedelta(days=n) for n in range(-3, 3)):
        for trip in data["trips"]:
            if not _runs(data, trip["calendar"], day):
                continue
            notes = [u["delay"] for u in data["updates"] if u["trip"] == trip["id"] and u["day"] == f"{day:%Y-%m-%d}"]
            planned = day + _span(trip["first"])
            while planned <= day + _span(trip["last"]):
                if notes == [None]:
                    expected = None
                else:
                    expected = max([planned] + [planned + timedelta(minutes=note) for note in notes])
                yield planned, expected, trip["line"], trip["id"], day
                planned += timedelta(minutes=trip["every"])


def reference(data):
    now = datetime.fromisoformat(data["now"])
    until = now + timedelta(minutes=data["within"])
    seen = [d for d in _departures(data) if now < (d[1] or d[0]) <= until]
    # Sorting is stable, so the least important order comes first.
    for part in (4, 3, 2, 0):
        seen.sort(key=lambda departure: departure[part])
    board = []
    for i, (planned, expected, line, trip, day) in enumerate(seen):
        ahead = sum(other[2] == line and other[1] is not None for other in seen[:i])
        if expected is None or ahead < data["per_line"]:
            board.append({
                "line": line, "trip": trip, "day": f"{day:%Y-%m-%d}", "planned": f"{planned:%H:%M}",
                "expected": expected and f"{expected:%H:%M}",
            })
    return board


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"

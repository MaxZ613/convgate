"""Smoke test: an event is put on the day that is written, whatever its offset."""
from datetime import date, timedelta


def solve(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {first + timedelta(days=n): 0 for n in range((last - first).days + 1)}
    for event in data["events"]:
        day = date.fromisoformat(event["at"][:10])
        if day in totals:
            totals[day] += event["value"]
    return [[day.isoformat(), total] for day, total in totals.items()]

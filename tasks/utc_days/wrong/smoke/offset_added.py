"""Smoke test: the offset is added to the local time instead of subtracted."""
from datetime import date, datetime, timedelta


def solve(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {first + timedelta(days=n): 0 for n in range((last - first).days + 1)}
    for event in data["events"]:
        local = datetime.fromisoformat(event["at"])
        day = (local.replace(tzinfo=None) + local.utcoffset()).date()
        if day in totals:
            totals[day] += event["value"]
    return [[day.isoformat(), total] for day, total in totals.items()]

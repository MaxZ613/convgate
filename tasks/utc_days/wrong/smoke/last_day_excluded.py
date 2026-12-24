"""Smoke test: the last day is left out."""
from datetime import date, datetime, timedelta, timezone


def solve(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {first + timedelta(days=n): 0 for n in range((last - first).days)}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(timezone.utc).date()
        if day in totals:
            totals[day] += event["value"]
    return [[day.isoformat(), total] for day, total in totals.items()]

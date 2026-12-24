"""Smoke test: a day with no events is left out."""
from datetime import date, datetime, timezone


def solve(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(timezone.utc).date()
        if first <= day <= last:
            totals[day] = totals.get(day, 0) + event["value"]
    return [[day.isoformat(), total] for day, total in sorted(totals.items())]

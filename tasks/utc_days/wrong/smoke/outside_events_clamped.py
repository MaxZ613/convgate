"""Smoke test: an event before or after the range is counted on the range's nearest day."""
from datetime import date, datetime, timedelta, timezone


def solve(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {first + timedelta(days=n): 0 for n in range((last - first).days + 1)}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(timezone.utc).date()
        totals[min(max(day, first), last)] += event["value"]
    return [[day.isoformat(), total] for day, total in totals.items()]

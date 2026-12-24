"""Smoke test: an offset's minus sign is applied to its hours but not to its minutes."""
from datetime import date, datetime, timedelta


def solve(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {first + timedelta(days=n): 0 for n in range((last - first).days + 1)}
    for event in data["events"]:
        local, zone = datetime.fromisoformat(event["at"][:19]), event["at"][19:]
        hours, minutes = (0, 0) if zone == "Z" else (int(part) for part in zone.split(":"))
        day = (local - timedelta(hours=hours, minutes=minutes)).date()
        if day in totals:
            totals[day] += event["value"]
    return [[day.isoformat(), total] for day, total in totals.items()]

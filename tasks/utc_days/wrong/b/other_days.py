"""Wrong: also lists days outside the range when they have events."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone


def solve(data):
    totals = defaultdict(int)
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    while day <= last:
        totals[day.isoformat()] = 0
        day += timedelta(days=1)
    for event in data["events"]:
        utc = datetime.fromisoformat(event["at"]).astimezone(timezone.utc)
        totals[utc.date().isoformat()] += event["value"]
    return [[day, totals[day]] for day in sorted(totals)]

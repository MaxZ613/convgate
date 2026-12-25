"""Wrong: lists only the days that have events."""
from collections import defaultdict
from datetime import datetime, timezone


def solve(data):
    totals = defaultdict(int)
    for event in data["events"]:
        utc = datetime.fromisoformat(event["at"]).astimezone(timezone.utc)
        totals[utc.date().isoformat()] += event["value"]
    return [[day, totals[day]] for day in sorted(totals) if data["first_day"] <= day <= data["last_day"]]

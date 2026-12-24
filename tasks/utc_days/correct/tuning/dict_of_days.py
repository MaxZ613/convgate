"""Convert each event to UTC with datetime, add it up in a dict, then read the dict day by day."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone


def solve(data):
    totals = defaultdict(int)
    for event in data["events"]:
        utc = datetime.fromisoformat(event["at"]).astimezone(timezone.utc)
        totals[utc.date().isoformat()] += event["value"]
    answer = []
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    while day <= last:
        answer.append([day.isoformat(), totals.get(day.isoformat(), 0)])
        day += timedelta(days=1)
    return answer

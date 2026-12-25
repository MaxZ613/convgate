"""Wrong: it takes the hours of a negative offset as negative but its minutes as positive."""
from collections import defaultdict
from datetime import date, datetime, timedelta


def to_utc(at):
    local, zone = datetime.fromisoformat(at[:19]), at[19:]
    if zone == "Z":
        return local
    hours, minutes = map(int, zone.split(":"))
    return local - timedelta(hours=hours, minutes=minutes)


def solve(data):
    totals = defaultdict(int)
    for event in data["events"]:
        totals[to_utc(event["at"]).date().isoformat()] += event["value"]
    answer = []
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    while day <= last:
        answer.append([day.isoformat(), totals.get(day.isoformat(), 0)])
        day += timedelta(days=1)
    return answer

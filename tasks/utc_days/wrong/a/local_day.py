"""Wrong: it takes the date as written in `at`, without converting it to UTC."""
from collections import defaultdict
from datetime import date, timedelta


def solve(data):
    totals = defaultdict(int)
    for event in data["events"]:
        totals[event["at"][:10]] += event["value"]
    answer = []
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    while day <= last:
        answer.append([day.isoformat(), totals.get(day.isoformat(), 0)])
        day += timedelta(days=1)
    return answer

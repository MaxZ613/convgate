"""Smoke test: takes the date as written and ignores the offset."""
from datetime import date, timedelta
from statistics import mean, stdev


def solve(data):
    totals = {}
    for event in data["events"]:
        day = date.fromisoformat(event["at"][:10])
        totals[day] = totals.get(day, 0) + event["value"]
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    answer = []
    while day <= last:
        window = [day - timedelta(days=back) for back in range(1, data["lookback"] + 1)]
        baseline = [totals[d] for d in window if d in totals]
        if day not in totals or len(baseline) < 2 or stdev(baseline) == 0:
            answer.append(None)
        else:
            answer.append((totals[day] - mean(baseline)) / stdev(baseline))
        day += timedelta(days=1)
    return answer

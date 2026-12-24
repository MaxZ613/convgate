"""Smoke test: a day with no events counts as a 0 in the baseline."""
from datetime import UTC, date, datetime, timedelta
from statistics import mean, stdev


def solve(data):
    totals = {}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(UTC).date()
        totals[day] = totals.get(day, 0) + event["value"]
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    answer = []
    while day <= last:
        window = [day - timedelta(days=back) for back in range(1, data["lookback"] + 1)]
        baseline = [totals.get(d, 0) for d in window]
        if day not in totals or stdev(baseline) == 0:
            answer.append(None)
        else:
            answer.append((totals[day] - mean(baseline)) / stdev(baseline))
        day += timedelta(days=1)
    return answer

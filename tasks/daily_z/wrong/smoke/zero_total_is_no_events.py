"""Smoke test: a day whose events sum to 0 is treated as a day without events."""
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
        baseline = [totals[d] for d in window if totals.get(d)]
        if not totals.get(day) or len(baseline) < 2 or stdev(baseline) == 0:
            answer.append(None)
        else:
            answer.append((totals[day] - mean(baseline)) / stdev(baseline))
        day += timedelta(days=1)
    return answer

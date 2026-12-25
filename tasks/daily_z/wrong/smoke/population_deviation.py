"""Smoke test: divides by n instead of n - 1."""
from datetime import UTC, date, datetime, timedelta
from statistics import mean, pstdev


def solve(data):
    totals = {}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(UTC).date()
        totals[day] = totals.get(day, 0) + event["value"]
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    answer = []
    while day <= last:
        window = [day - timedelta(days=back) for back in range(1, data["lookback"] + 1)]
        baseline = [totals[d] for d in window if d in totals]
        if day not in totals or len(baseline) < 2 or pstdev(baseline) == 0:
            answer.append(None)
        else:
            answer.append((totals[day] - mean(baseline)) / pstdev(baseline))
        day += timedelta(days=1)
    return answer

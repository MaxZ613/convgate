"""Smoke test: the baseline is the last `lookback` days that have events, however old they are."""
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
        baseline = [totals[d] for d in sorted(totals) if d < day][-data["lookback"]:]
        if day not in totals or len(baseline) < 2 or stdev(baseline) == 0:
            answer.append(None)
        else:
            answer.append((totals[day] - mean(baseline)) / stdev(baseline))
        day += timedelta(days=1)
    return answer

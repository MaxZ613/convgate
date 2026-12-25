"""Wrong: rounds each score to 4 decimals."""
import statistics
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta


def solve(data):
    by_day = defaultdict(list)
    for event in data["events"]:
        by_day[datetime.fromisoformat(event["at"]).astimezone(UTC).date()].append(event["value"])
    totals = {day: sum(values) for day, values in by_day.items()}

    def score(day):
        if day not in totals:
            return None
        window = (day - timedelta(days=back) for back in range(1, data["lookback"] + 1))
        baseline = [totals[d] for d in window if d in totals]
        if len(baseline) < 2:
            return None
        deviation = statistics.stdev(baseline)
        if deviation == 0:
            return None
        return round((totals[day] - statistics.mean(baseline)) / deviation, 4)

    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    return [score(first + timedelta(days=i)) for i in range((last - first).days + 1)]

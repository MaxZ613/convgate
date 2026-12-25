"""Let the standard library do the work: datetime for the days, statistics for the scores."""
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
        return (totals[day] - statistics.mean(baseline)) / deviation if deviation else None

    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    return [score(first + timedelta(days=i)) for i in range((last - first).days + 1)]

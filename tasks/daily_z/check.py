"""The reference answer, and the check the graders use. The check accepts every answer spec.md allows."""
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from math import inf
from statistics import mean, stdev


def reference(data):
    totals = {}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(timezone.utc).date()
        totals[day] = totals.get(day, 0) + event["value"]
    day, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    answer = []
    while day <= last:
        before = [day - timedelta(days=back) for back in range(1, data["lookback"] + 1)]
        baseline = [totals[d] for d in before if d in totals]
        # The totals are integers, so the deviation is 0 exactly when they are all the same.
        if day not in totals or len(set(baseline)) < 2:
            answer.append(None)
        else:
            answer.append((totals[day] - mean(baseline)) / stdev(baseline))
        day += timedelta(days=1)
    return answer


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} entries"
    for i, (got, want) in enumerate(zip(output, expected)):
        if want is None:
            if got is not None:
                return f"entry {i}: not null"
        elif type(got) not in (int, float) or not -inf < got < inf:
            return f"entry {i}: not a number"
        elif abs(Fraction(got) - Fraction(want)) > Fraction(1, 10**6) * max(1, abs(Fraction(want))):
            return f"entry {i}: {got if type(got) is float else 'an integer'}, not {want}"
    return None

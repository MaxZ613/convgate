"""The reference answer, and the check the graders use. The spec allows exactly one answer per input."""
from datetime import date, datetime, timedelta, timezone


def reference(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    totals = {first + timedelta(days=n): 0 for n in range((last - first).days + 1)}
    for event in data["events"]:
        day = datetime.fromisoformat(event["at"]).astimezone(timezone.utc).date()
        if day in totals:
            totals[day] += event["value"]
    return [[day.isoformat(), total] for day, total in totals.items()]


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} days"
    for i, (pair, (day, total)) in enumerate(zip(output, expected)):
        if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
            return f"item {i}: {pair!r} is not a [string, integer] pair"
        if pair[0] != day:
            return f"item {i}: day {pair[0]!r}, not {day!r}"
        if pair[1] != total:
            return f"{day}: total {pair[1]}, not {total}"
    return None

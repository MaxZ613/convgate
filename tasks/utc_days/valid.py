"""Which inputs spec.md allows."""
import re
from datetime import date

BIG = 2**53
AT = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:Z|[+-]([0-9]{2}):([0-5][0-9]))")


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "events", "first_day", "last_day"):
        yield "the input needs exactly the keys events, first_day and last_day"
    first, last = _date(data["first_day"]), _date(data["last_day"])
    if first is None or last is None:
        yield "first_day or last_day is not a date from 1900-01-01 to 2100-12-31"
    if first > last:
        yield "first_day is after last_day"
    if (last - first).days + 1 > 400:
        yield "the output has more than 400 days"
    events = data["events"]
    if type(events) is not list or len(events) > 100:
        yield "events is not a list of at most 100"
    for n, event in enumerate(events):
        if not _has_keys(event, "at", "value"):
            yield f"event {n} needs exactly the keys at and value"
        if not _is_time(event["at"]):
            yield f"at of event {n} is not an allowed time with an offset of at most 14 hours"
        if type(event["value"]) is not int or abs(event["value"]) >= BIG:
            yield f"value of event {n} is not an integer below 2^53 in size"
    values = [event["value"] for event in events]
    if max(sum(v for v in values if v > 0), -sum(v for v in values if v < 0)) >= BIG:
        yield "values can add up to 2^53 or more in size"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _date(text):
    if type(text) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return None
    try:
        day = date.fromisoformat(text)
    except ValueError:
        return None
    return day if 1900 <= day.year <= 2100 else None


def _is_time(text):
    match = AT.fullmatch(text) if type(text) is str else None
    if not match or not _date(match[1]):
        return False
    return match[3] is None or int(match[3]) * 60 + int(match[4]) <= 14 * 60

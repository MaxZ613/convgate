"""Which inputs spec.md allows."""
import re
from datetime import date

AT = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:Z|([+-][0-9]{2}):([0-5][0-9]))")


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "events", "first_day", "last_day", "lookback"):
        yield "the input needs exactly the keys events, first_day, last_day and lookback"
    first, last = _date(data["first_day"]), _date(data["last_day"])
    if first is None or last is None:
        yield "first_day or last_day is not a date in the years 2000 to 2099"
    if first > last:
        yield "first_day is after last_day"
    if (last - first).days + 1 > 100:
        yield "there are more than 100 days from first_day to last_day"
    if not _is_int(data["lookback"], 2, 60):
        yield "lookback is not an integer from 2 to 60"
    events = data["events"]
    if type(events) is not list or len(events) > 100:
        yield "events is not a list of at most 100"
    for n, event in enumerate(events):
        if not _has_keys(event, "at", "value"):
            yield f"event {n} needs exactly the keys at and value"
        if not _is_time(event["at"]):
            yield f"at of event {n} is not an allowed time with an offset from -12:00 to +14:00"
        if not _is_int(event["value"], -100, 100):
            yield f"value of event {n} is not an integer from -100 to 100"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _is_int(value, low, high):
    return type(value) is int and low <= value <= high


def _date(text):
    if type(text) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return None
    try:
        day = date.fromisoformat(text)
    except ValueError:
        return None
    return day if 2000 <= day.year <= 2099 else None


def _is_time(text):
    match = AT.fullmatch(text) if type(text) is str else None
    if not match or not _date(match[1]):
        return False
    if match[3] is None:
        return True
    minutes = int(match[3][1:]) * 60 + int(match[4])
    return minutes <= (12 if match[3][0] == "-" else 14) * 60

"""What spec.md promises about the input."""
import re
from datetime import datetime, timedelta

NUMBERS = {"months": (1, 12), "quorum": (1, 10), "join_gap": (0, 1440), "min_length": (0, 1440), "notice": (0, 720),
           "allowance": (0, 50_000)}
LONGEST = timedelta(days=7)


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "first_month", "reports", "maintenance", *NUMBERS):
        yield "the input does not have exactly the nine keys"
    for name, (low, high) in NUMBERS.items():
        if type(data[name]) is not int or not low <= data[name] <= high:
            yield f"{name} is not a whole number from {low} to {high}"
    first = data["first_month"]
    if type(first) is not str or not re.fullmatch("20[0-9]{2}-(0[1-9]|1[0-2])", first):
        yield "first_month is not a month from 2000 to 2099"
    if int(first[:4]) * 12 + int(first[5:]) - 1 + data["months"] > 2100 * 12:
        yield "the report goes on after 2099"
    for name, most in [("reports", 60), ("maintenance", 30)]:
        if type(data[name]) is not list or len(data[name]) > most:
            yield f"{name} is not a list of at most {most}"
    for report in data["reports"]:
        if not _keys(report, "probe", "start", "end"):
            yield "a report does not have exactly the three keys"
        if type(report["probe"]) is not str or not re.fullmatch("[a-z]{1,12}", report["probe"]):
            yield "the name of a probe is not 1 to 12 letters a to z"
        start, end = _time(report["start"]), _time(report["end"])
        if not start or not end:
            yield "a report has a time that is not a minute from 2000 to 2099"
        if end < start:
            yield "a report ends before it starts"
        if end - start > LONGEST:
            yield "a report is longer than 7 days"
    for window in data["maintenance"]:
        if not _keys(window, "start", "end", "announced"):
            yield "a window does not have exactly the three keys"
        start, end, announced = (_time(window[name]) for name in ("start", "end", "announced"))
        if not start or not end or not announced:
            yield "a window has a time that is not a minute from 2000 to 2099"
        if end <= start:
            yield "a window does not end after its start"
        if end - start > LONGEST:
            yield "a window is longer than 7 days"
        if announced > start:
            yield "a window is announced after its start"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _time(text):
    """The time as a datetime, or None if it is not one."""
    if type(text) is not str or not re.fullmatch("20[0-9]{2}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}", text):
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M")
    except ValueError:
        return None

"""Which inputs spec.md allows."""
import re
from datetime import date


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "principal", "rate", "start", "first_due", "every", "count", "holidays", "extras"):
        yield "the input needs exactly the keys principal, rate, start, first_due, every, count, holidays and extras"
    for name, low, high in ("principal", 10000, 10**9), ("rate", 0, 3000), ("every", 1, 12), ("count", 1, 60):
        if not _is_int(data[name], low, high):
            yield f"{name} is not an integer from {low} to {high}"
    start, first_due = _date(data["start"]), _date(data["first_due"])
    if start is None or first_due is None:
        yield "start or first_due is not a date in the years 2000 to 2099"
    if first_due <= start:
        yield "first_due is not later than start"
    if first_due.year * 12 + first_due.month - 1 + (data["count"] - 1) * data["every"] >= 2100 * 12:
        yield "the last due date is after the year 2099"

    holidays, extras = data["holidays"], data["extras"]
    if type(holidays) is not list or len(holidays) > 10:
        yield "holidays is not a list of at most 10"
    if any(_date(day) is None for day in holidays):
        yield "a holiday is not a date in the years 2000 to 2099"
    if len(set(holidays)) < len(holidays):
        yield "a holiday is listed twice"
    if type(extras) is not list or len(extras) > 20:
        yield "extras is not a list of at most 20"
    for n, extra in enumerate(extras):
        if not _has_keys(extra, "date", "amount"):
            yield f"extra payment {n} needs exactly the keys date and amount"
        if not _is_int(extra["amount"], 1, 10**9):
            yield f"the amount of extra payment {n} is not an integer from 1 to 1000000000"
        day = _date(extra["date"])
        if day is None:
            yield f"the date of extra payment {n} is not a date in the years 2000 to 2099"
        if day <= start:
            yield f"extra payment {n} is not dated later than start"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _is_int(value, low, high):
    return type(value) is int and low <= value <= high


def _date(text):
    if type(text) is not str or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None

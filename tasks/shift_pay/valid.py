"""Which inputs spec.md allows."""
import re
from datetime import date, datetime, timedelta

RULES = {
    "break_after": (60, 1440),
    "break_minutes": (0, 60),
    "weekly_limit": (0, 10080),
    "night_percent": (0, 200),
    "overtime_percent": (0, 200),
    "holiday_percent": (0, 200),
}


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "site", "rules", "employees", "shifts"):
        yield "the input needs exactly the keys site, rules, employees and shifts"
    site, rules, employees, shifts = data["site"], data["rules"], data["employees"], data["shifts"]

    if not _has_keys(site, "utc_offset", "holidays"):
        yield "site needs exactly the keys utc_offset and holidays"
    if not _is_offset(site["utc_offset"]):
        yield "utc_offset is not an offset from -12:00 to +14:00"
    holidays = site["holidays"]
    if type(holidays) is not list or len(holidays) > 50:
        yield "holidays is not a list of at most 50"
    if not all(_is_date(day) for day in holidays):
        yield "a holiday is not a date in the years 2000 to 2099"
    if len(set(holidays)) < len(holidays):
        yield "a holiday is listed twice"

    if not _has_keys(rules, *RULES):
        yield f"rules needs exactly the keys {', '.join(RULES)}"
    for name, (low, high) in RULES.items():
        if not _is_int(rules[name], low, high):
            yield f"{name} is not an integer from {low} to {high}"

    if type(employees) is not list or len(employees) > 20:
        yield "employees is not a list of at most 20"
    for n, employee in enumerate(employees):
        if not _has_keys(employee, "id", "rate"):
            yield f"employee {n} needs exactly the keys id and rate"
        if type(employee["id"]) is not str or not re.fullmatch("[a-z0-9]{1,20}", employee["id"]):
            yield f"the id of employee {n} is not 1 to 20 characters a to z or digits"
        if not _is_int(employee["rate"], 1, 20000):
            yield f"the rate of employee {n} is not an integer from 1 to 20000"
    spans = {employee["id"]: [] for employee in employees}
    if len(spans) < len(employees):
        yield "an employee id is used twice"

    if type(shifts) is not list or len(shifts) > 100:
        yield "shifts is not a list of at most 100"
    for n, shift in enumerate(shifts):
        if not _has_keys(shift, "employee", "start", "end"):
            yield f"shift {n} needs exactly the keys employee, start and end"
        if type(shift["employee"]) is not str or shift["employee"] not in spans:
            yield f"the employee of shift {n} is not in employees"
        start, end = _time(shift["start"]), _time(shift["end"])
        if start is None or end is None:
            yield f"start or end of shift {n} is not an allowed time in the years 2000 to 2099"
        if not timedelta(minutes=1) <= end - start <= timedelta(hours=24):
            yield f"shift {n} does not last from 1 minute to 24 hours"
        spans[shift["employee"]].append((start, end))
    for name, worked in spans.items():
        worked.sort()
        if any(later[0] < earlier[1] for earlier, later in zip(worked, worked[1:])):
            yield f"two shifts of {name} overlap"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _is_int(value, low, high):
    return type(value) is int and low <= value <= high


def _is_offset(text):
    if type(text) is not str or not re.fullmatch("[+-][0-9]{2}:[0-5][0-9]", text):
        return False
    return int(text[1:3]) * 60 + int(text[4:]) <= (12 if text[0] == "-" else 14) * 60


def _is_date(text):
    if type(text) is not str or not re.fullmatch("20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _time(text):
    """The UTC time as a datetime without a zone, or None."""
    if type(text) is not str or not re.fullmatch("[0-9-]{10}T([01][0-9]|2[0-3]):[0-5][0-9]Z", text):
        return None
    return datetime.fromisoformat(text[:-1]) if _is_date(text[:10]) else None

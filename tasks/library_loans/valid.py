"""Why spec.md does not allow an input, written from the spec alone."""
import re
from datetime import date

TOP = {"today", "grace", "closed_weekdays", "closed_dates", "open_dates", "kinds", "loans"}
LOAN = {"member", "kind", "borrowed", "requests", "reserved", "returned"}
KIND = {"days": (1, 100), "renewal_days": (1, 100), "max_renewals": (0, 10)}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != TOP:
        return "the input needs exactly the keys " + ", ".join(sorted(TOP))
    if not _is_date(data["today"]):
        return "today must be a real date in 2000 to 2099"
    if not _whole(data["grace"], 0, 10):
        return "grace must be a whole number from 0 to 10"
    weekdays = data["closed_weekdays"]
    if not isinstance(weekdays, list) or not all(_whole(day, 1, 7) for day in weekdays):
        return "closed_weekdays must be a list of numbers from 1 to 7"
    if len(set(weekdays)) != len(weekdays) or len(weekdays) > 6:
        return "closed_weekdays must be at most 6 different weekdays"
    for key in ("closed_dates", "open_dates"):
        if not _is_date_list(data[key], 40):
            return f"{key} must be at most 40 different real dates"
    if set(data["closed_dates"]) & set(data["open_dates"]):
        return "a date is in both closed_dates and open_dates"
    kinds = data["kinds"]
    if not isinstance(kinds, dict) or not 1 <= len(kinds) <= 6:
        return "there must be 1 to 6 kinds"
    for name, kind in kinds.items():
        if not _is_name(name):
            return "a kind must be 1 to 12 letters a to z"
        if not isinstance(kind, dict) or set(kind) != set(KIND):
            return f"kind {name} needs exactly the keys " + ", ".join(KIND)
        for key, (low, high) in KIND.items():
            if not _whole(kind[key], low, high):
                return f"kind {name}: {key} must be a whole number from {low} to {high}"
    if not isinstance(data["loans"], list) or len(data["loans"]) > 60:
        return "loans must be a list of at most 60"
    dates = [data["today"], *data["closed_dates"], *data["open_dates"]]
    for index, loan in enumerate(data["loans"]):
        reason = _loan_problem(loan, kinds, data["today"])
        if reason:
            return f"loan {index}: {reason}"
        dates += [loan["borrowed"], *loan["requests"]]
        dates += [loan[key] for key in ("reserved", "returned") if loan[key] is not None]
    if (date.fromisoformat(max(dates)) - date.fromisoformat(min(dates))).days > 400:
        return "the dates are more than 400 days apart"
    return None


def _loan_problem(loan, kinds, today):
    if not isinstance(loan, dict) or set(loan) != LOAN:
        return "a loan needs exactly the keys " + ", ".join(sorted(LOAN))
    if not _is_name(loan["member"]):
        return "member must be 1 to 12 letters a to z"
    if not isinstance(loan["kind"], str) or loan["kind"] not in kinds:
        return "kind is not one of the kinds"
    if not _is_date(loan["borrowed"]) or loan["borrowed"] > today:
        return "borrowed must be a real date, not after today"
    for key in ("reserved", "returned"):
        day = loan[key]
        if day is not None and not (_is_date(day) and loan["borrowed"] <= day <= today):
            return f"{key} must be null or a real date from borrowed to today"
    if not _is_date_list(loan["requests"], 10):
        return "requests must be at most 10 different real dates"
    for day in loan["requests"]:
        if not loan["borrowed"] < day <= today:
            return "a request must be later than borrowed and not after today"
        if loan["returned"] is not None and day >= loan["returned"]:
            return "a request must be earlier than returned"
    return None


def _is_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _is_date_list(value, most):
    if not isinstance(value, list) or len(value) > most:
        return False
    return all(map(_is_date, value)) and len(set(value)) == len(value)


def _is_name(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z]{1,12}", value) is not None


def _whole(value, low, high):
    return type(value) is int and low <= value <= high

"""Which inputs spec.md allows."""
import re
from datetime import datetime, timedelta


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    """Each check may rely on the ones before it, as only the first problem is asked for."""
    if not _has_keys(data, "observed_until", "activity_types", "closing_types", "days", "users", "events"):
        yield "the input needs exactly the keys observed_until, activity_types, closing_types, days, users and events"
    until, days, users, events = data["observed_until"], data["days"], data["users"], data["events"]
    times = [_time(until)]
    if times[0] is None:
        yield "observed_until is not an allowed time"

    for name in "activity_types", "closing_types":
        types = data[name]
        if type(types) is not list or len(types) > 10 or any(type(kind) is not str for kind in types):
            yield f"{name} is not a list of at most 10 texts"
        if len(set(types)) < len(types):
            yield f"{name} has a repeat"
    if set(data["activity_types"]) & set(data["closing_types"]):
        yield "activity_types and closing_types have a type in common"

    if type(days) is not list or not 1 <= len(days) <= 20:
        yield "days is not a list of 1 to 20"
    if any(type(day) is not int or not 0 <= day <= 100 for day in days):
        yield "an entry of days is not an integer from 0 to 100"
    if any(low >= high for low, high in zip(days, days[1:])):
        yield "days does not increase"

    if type(users) is not list or len(users) > 200:
        yield "users is not a list of at most 200"
    for n, user in enumerate(users):
        if not _has_keys(user, "id", "utc_offset"):
            yield f"user {n} needs exactly the keys id and utc_offset"
        if type(user["id"]) is not str:
            yield f"the id of user {n} is not text"
        if _offset(user["utc_offset"]) is None:
            yield f"utc_offset of user {n} is not an offset from -12:00 to +14:00"
    ids = {user["id"] for user in users}
    if len(ids) < len(users):
        yield "a user id is used twice"

    if type(events) is not list or len(events) > 1000:
        yield "events is not a list of at most 1000"
    for n, event in enumerate(events):
        if not _has_keys(event, "user", "type", "at"):
            yield f"event {n} needs exactly the keys user, type and at"
        if type(event["user"]) is not str or event["user"] not in ids:
            yield f"the user of event {n} is not in users"
        if type(event["type"]) is not str:
            yield f"the type of event {n} is not text"
        times.append(_time(event["at"]))
        if times[-1] is None:
            yield f"at of event {n} is not an allowed time"
    if max(times) - min(times) > timedelta(days=400):
        yield "two times are more than 400 days apart"


def _has_keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _offset(text):
    """The offset as a timedelta, or None."""
    if type(text) is not str or not re.fullmatch("[+-][0-9]{2}:[0-5][0-9]", text):
        return None
    minutes = int(text[1:3]) * 60 + int(text[4:])
    if minutes > (12 if text[0] == "-" else 14) * 60:
        return None
    return timedelta(minutes=-minutes if text[0] == "-" else minutes)


def _time(text):
    """The UTC time as a datetime without a zone, or None."""
    form = "[0-9]{4}-[0-9]{2}-[0-9]{2}T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9][+-][0-9:]{5}"
    if type(text) is not str or not re.fullmatch(form, text) or _offset(text[19:]) is None:
        return None
    try:
        local = datetime.fromisoformat(text[:19])
    except ValueError:
        return None
    return local - _offset(text[19:]) if 2001 <= local.year <= 2098 else None

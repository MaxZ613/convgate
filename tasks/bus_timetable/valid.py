"""What spec.md promises about the input."""
import re
from datetime import date

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def problem(data):
    """Why the spec does not allow this input, or None."""
    return next(_problems(data), None)


def _problems(data):
    if not _keys(data, "calendars", "exceptions", "holidays", "trips", "updates", "now", "within", "per_line"):
        yield "the input does not have exactly the eight keys"
    for name, most in [("calendars", 20), ("exceptions", 100), ("holidays", 50), ("trips", 50), ("updates", 100)]:
        if type(data[name]) is not list or len(data[name]) > most:
            yield f"{name} is not a list of at most {most}"
    if not _whole(data["within"], 1, 1440):
        yield "within is not a whole number from 1 to 1440"
    if not _whole(data["per_line"], 1, 20):
        yield "per_line is not a whole number from 1 to 20"
    now = data["now"]
    if type(now) is not str or not re.fullmatch(".{10} ([01][0-9]|2[0-3]):[0-5][0-9]", now) or not _day(now[:10]):
        yield "now is not a day and a time"
    if not "2001" <= now[:4] <= "2098":
        yield "now is not in the years 2001 to 2098"
    if not all(_day(day) for day in data["holidays"]):
        yield "a holiday is not a day from 2000 to 2099"
    if _repeats(data["holidays"]):
        yield "a holiday is listed twice"
    yield from _calendar_problems(data["calendars"])
    yield from _exception_problems(data["exceptions"], {calendar["id"] for calendar in data["calendars"]})
    yield from _trip_problems(data["trips"], {calendar["id"] for calendar in data["calendars"]})
    yield from _update_problems(data["updates"], {trip["id"] for trip in data["trips"]})


def _calendar_problems(calendars):
    for calendar in calendars:
        if not _keys(calendar, "id", "weekdays", "from", "to"):
            yield "a calendar does not have exactly its four keys"
        if not _id(calendar["id"]):
            yield "a calendar id is not 1 to 8 letters a to z"
        weekdays = calendar["weekdays"]
        if type(weekdays) is not list or not all(type(day) is str and day in WEEKDAYS for day in weekdays):
            yield "weekdays is not a list of weekdays"
        if _repeats(weekdays):
            yield "a calendar has a weekday twice"
        if not _day(calendar["from"]) or not _day(calendar["to"]):
            yield "the period of a calendar does not run between days from 2000 to 2099"
        if calendar["to"] < calendar["from"]:
            yield "a calendar ends before it starts"
    if _repeats([calendar["id"] for calendar in calendars]):
        yield "two calendars have the same id"


def _exception_problems(exceptions, calendars):
    for exception in exceptions:
        if not _keys(exception, "calendar", "day", "runs"):
            yield "an exception does not have exactly its three keys"
        if type(exception["calendar"]) is not str or exception["calendar"] not in calendars:
            yield "an exception is for a calendar that does not exist"
        if not _day(exception["day"]):
            yield "the day of an exception is not a day from 2000 to 2099"
        if type(exception["runs"]) is not bool:
            yield "runs is neither true nor false"
    if _repeats([(exception["calendar"], exception["day"]) for exception in exceptions]):
        yield "a calendar has two exceptions on one day"


def _trip_problems(trips, calendars):
    for trip in trips:
        if not _keys(trip, "id", "line", "calendar", "first", "last", "every"):
            yield "a trip does not have exactly its six keys"
        if not _id(trip["id"]):
            yield "a trip id is not 1 to 8 letters a to z"
        if type(trip["calendar"]) is not str or trip["calendar"] not in calendars:
            yield "a trip has a calendar that does not exist"
        if not _whole(trip["line"], 1, 999):
            yield "a line is not a whole number from 1 to 999"
        if not _whole(trip["every"], 5, 1440):
            yield "every is not a whole number from 5 to 1440"
        if not _service_time(trip["first"]) or not _service_time(trip["last"]):
            yield "first or last is not a time from 00:00 to 29:59"
        if trip["last"] < trip["first"]:
            yield "the last time of a trip is before its first"
    if _repeats([trip["id"] for trip in trips]):
        yield "two trips have the same id"


def _update_problems(updates, trips):
    for update in updates:
        if not _keys(update, "trip", "day", "delay"):
            yield "an update does not have exactly its three keys"
        if type(update["trip"]) is not str or update["trip"] not in trips:
            yield "an update is for a trip that does not exist"
        if not _day(update["day"]):
            yield "the day of an update is not a day from 2000 to 2099"
        if update["delay"] is not None and not _whole(update["delay"], -60, 600):
            yield "a delay is neither a whole number from -60 to 600 nor null"
    if _repeats([(update["trip"], update["day"]) for update in updates]):
        yield "a trip has two updates on one day"


def _keys(value, *names):
    return type(value) is dict and set(value) == set(names)


def _whole(value, low, high):
    return type(value) is int and low <= value <= high


def _repeats(values):
    return len(set(values)) < len(values)


def _id(text):
    return type(text) is str and re.fullmatch("[a-z]{1,8}", text) is not None


def _service_time(text):
    return type(text) is str and re.fullmatch("[0-2][0-9]:[0-5][0-9]", text) is not None


def _day(text):
    if type(text) is not str or not re.fullmatch("20[0-9]{2}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True

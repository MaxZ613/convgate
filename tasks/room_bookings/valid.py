"""Why spec.md does not allow an input, written from the spec alone."""
import re
from datetime import date

SERIES = {
    "id", "room", "priority", "first", "repeat", "every", "weekdays", "times", "stop", "start", "minutes", "skip",
    "moves",
}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != {"from", "to", "closed", "rooms", "series"}:
        return "the input needs exactly the keys from, to, closed, rooms and series"
    if not _is_date(data["from"]) or not _is_date(data["to"]):
        return "from and to must be real dates in 2000 to 2099"
    if not 0 <= (date.fromisoformat(data["to"]) - date.fromisoformat(data["from"])).days <= 61:
        return "the period must have 1 to 62 days"
    if not _is_date_list(data["closed"], 50):
        return "closed must be at most 50 different dates"
    if not isinstance(data["rooms"], list) or len(data["rooms"]) > 10:
        return "rooms must be a list of at most 10"
    for room in data["rooms"]:
        if not isinstance(room, dict) or set(room) != {"name", "gap"}:
            return "a room needs exactly the keys name and gap"
        if not _is_name(room["name"]):
            return "a room's name must be 1 to 12 letters a to z"
        if not _whole(room["gap"], 0, 120):
            return "gap must be a whole number from 0 to 120"
    names = [room["name"] for room in data["rooms"]]
    if len(set(names)) != len(names):
        return "two rooms have the same name"
    if not isinstance(data["series"], list) or len(data["series"]) > 20:
        return "series must be a list of at most 20"
    dates = [data["from"], data["to"], *data["closed"]]
    ids = []
    for index, series in enumerate(data["series"]):
        reason = _series_problem(series, names)
        if reason:
            return f"series {index}: {reason}"
        ids.append(series["id"])
        dates += [series["first"], *series["skip"], *([series["stop"]] if series["stop"] else [])]
        dates += [move[key] for move in series["moves"] for key in ("date", "to_date")]
    if len(set(ids)) != len(ids):
        return "two series have the same id"
    if (date.fromisoformat(max(dates)) - date.fromisoformat(min(dates))).days > 1000:
        return "the dates are more than 1000 days apart"
    return None


def _series_problem(series, rooms):
    if not isinstance(series, dict) or set(series) != SERIES:
        return "a series needs exactly the keys " + ", ".join(sorted(SERIES))
    if not _is_name(series["id"]):
        return "id must be 1 to 12 letters a to z"
    if not isinstance(series["room"], str) or series["room"] not in rooms:
        return "room is not one of the rooms"
    for key, high in (("priority", 9), ("every", 12), ("minutes", 1440)):
        if not _whole(series[key], 1, high):
            return f"{key} must be a whole number from 1 to {high}"
    if not _is_date(series["first"]):
        return "first must be a real date in 2000 to 2099"
    if series["repeat"] not in ("weekly", "monthly"):
        return "repeat must be weekly or monthly"
    weekdays = series["weekdays"]
    if not isinstance(weekdays, list) or not all(_whole(day, 1, 7) for day in weekdays):
        return "weekdays must be a list of numbers from 1 to 7"
    if len(set(weekdays)) != len(weekdays):
        return "weekdays has a repeat"
    if bool(weekdays) != (series["repeat"] == "weekly"):
        return "a weekly series needs a weekday and a monthly one has none"
    if series["times"] is not None and not _whole(series["times"], 1, 200):
        return "times must be null or a whole number from 1 to 200"
    if series["stop"] is not None and not _is_date(series["stop"]):
        return "stop must be null or a real date in 2000 to 2099"
    if not _is_time(series["start"]):
        return "start must be a time from 00:00 to 23:59"
    if not _is_date_list(series["skip"], 20):
        return "skip must be at most 20 different dates"
    if not isinstance(series["moves"], list) or len(series["moves"]) > 20:
        return "moves must be a list of at most 20"
    for move in series["moves"]:
        if not isinstance(move, dict) or set(move) != {"date", "to_date", "to_start"}:
            return "a move needs exactly the keys date, to_date and to_start"
        if not _is_date(move["date"]) or not _is_date(move["to_date"]) or not _is_time(move["to_start"]):
            return "a move needs two real dates in 2000 to 2099 and a time from 00:00 to 23:59"
    if len({move["date"] for move in series["moves"]}) != len(series["moves"]):
        return "two moves have the same date"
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


def _is_time(value):
    return isinstance(value, str) and re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", value) is not None


def _is_name(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z]{1,12}", value) is not None


def _whole(value, low, high):
    return type(value) is int and low <= value <= high

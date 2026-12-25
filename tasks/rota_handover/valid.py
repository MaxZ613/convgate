"""Why spec.md does not allow an input, written from the spec alone."""
import re
from datetime import datetime, timedelta

TOP = {"people", "first_day", "handover", "turn_days", "turns", "days_off", "swaps", "covers", "report"}


def problem(data):
    """The first broken promise as text, or None if the input is allowed."""
    if not isinstance(data, dict) or set(data) != TOP:
        return "the input needs exactly the keys " + ", ".join(sorted(TOP))
    people = data["people"]
    if not isinstance(people, list) or not 2 <= len(people) <= 12:
        return "there must be 2 to 12 people"
    if not all(isinstance(name, str) and re.fullmatch(r"[a-z]{1,12}", name) for name in people):
        return "a name must be 1 to 12 letters a to z"
    if len(set(people)) != len(people):
        return "two people have the same name"
    if not _is_date(data["first_day"]):
        return "first_day must be a real date in 2000 to 2099"
    if not isinstance(data["handover"], str) or _moment(f"{data['first_day']}T{data['handover']}") is None:
        return "handover must be a time from 00:00 to 23:59"
    if not _whole(data["turn_days"], 1, 14) or not _whole(data["turns"], 1, 60):
        return "turn_days must be from 1 to 14 and turns from 1 to 60"
    if not isinstance(data["days_off"], list) or len(data["days_off"]) > 200:
        return "days_off must be a list of at most 200"
    for off in data["days_off"]:
        if not isinstance(off, dict) or set(off) != {"person", "date"}:
            return "a day off needs exactly the keys person and date"
        if off["person"] not in people or not _is_date(off["date"]):
            return "a day off needs one of the people and a real date in 2000 to 2099"
    if len({(off["person"], off["date"]) for off in data["days_off"]}) != len(data["days_off"]):
        return "days_off has a repeat"
    if not isinstance(data["swaps"], list) or len(data["swaps"]) > 20:
        return "swaps must be a list of at most 20"
    for swap in data["swaps"]:
        if not isinstance(swap, list) or len(swap) != 2 or not all(_whole(turn, 1, data["turns"]) for turn in swap):
            return "a swap must be a pair of turn numbers"
        if swap[0] == swap[1]:
            return "a swap needs two different turns"
    if not isinstance(data["covers"], list) or len(data["covers"]) > 20:
        return "covers must be a list of at most 20"
    for cover in data["covers"]:
        if not isinstance(cover, dict) or set(cover) != {"person", "start", "end"} or cover["person"] not in people:
            return "a cover needs exactly the keys person, start and end, and one of the people"
        if not _is_period(cover):
            return "a cover must start before it ends, at real times in 2000 to 2099"
    report = data["report"]
    if not isinstance(report, dict) or set(report) != {"start", "end"} or not _is_period(report):
        return "report needs exactly the keys start and end, at real times in 2000 to 2099, start before end"
    first = _moment(f"{data['first_day']}T{data['handover']}")
    last = first + timedelta(days=data["turn_days"] * data["turns"])
    if _moment(report["start"]) < first or _moment(report["end"]) > last:
        return "report must lie within the rota"
    return None


def _is_period(value):
    start, end = _moment(value["start"]), _moment(value["end"])
    return start is not None and end is not None and start < end


def _is_date(value):
    return isinstance(value, str) and _moment(f"{value}T00:00") is not None


def _moment(value):
    if not isinstance(value, str) or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", value):
        return None
    try:
        moment = datetime.strptime(value, "%Y-%m-%dT%H:%M")
    except ValueError:
        return None
    return moment


def _whole(value, low, high):
    return type(value) is int and low <= value <= high

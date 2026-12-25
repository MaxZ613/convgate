"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Builds dates by stepping from week to week and month to month, counts time in whole minutes, and marks the minutes each
granted booking keeps others out of.
"""
import json
from calendar import monthrange
from datetime import date, timedelta
from itertools import count, islice, takewhile


def _weekly(series, first):
    week = first.toordinal() - first.weekday()
    for number in count(0, series["every"]):
        for weekday in sorted(series["weekdays"]):
            ordinal = week + 7 * number + weekday - 1
            if ordinal >= first.toordinal():
                yield date.fromordinal(ordinal)


def _monthly(series, first):
    for number in count(0, series["every"]):
        year, month = divmod(first.year * 12 + first.month - 1 + number, 12)
        if first.day <= monthrange(year, month + 1)[1]:
            yield date(year, month + 1, first.day)


def _series_dates(series, horizon):
    dates = (_weekly if series["repeat"] == "weekly" else _monthly)(series, date.fromisoformat(series["first"]))
    if series["stop"] is not None:
        dates = takewhile(lambda day: day.isoformat() < series["stop"], dates)
    return takewhile(lambda day: day <= horizon, islice(dates, series["times"]))


def reference(data):
    zero = date.fromisoformat(data["from"])
    length = (date.fromisoformat(data["to"]) - zero).days + 1
    horizon = zero + timedelta(days=1100)
    closed = {(date.fromisoformat(day) - zero).days for day in data["closed"]}

    waiting = []
    for place, series in enumerate(data["series"]):
        dates = {day.isoformat() for day in _series_dates(series, horizon)} - set(series["skip"])
        held = {day: (day, series["start"], False) for day in dates}
        for move in series["moves"]:
            if move["date"] in dates:
                held[move["date"]] = (move["to_date"], move["to_start"], True)
        for original, (day, start, moved) in held.items():
            number = (date.fromisoformat(day) - zero).days
            if 0 <= number < length and number not in closed:
                waiting.append((9 - series["priority"], moved, place, original, number, day, start))

    taken = {room["name"]: {} for room in data["rooms"]}  # {minute: (start, series) of the granted booking that uses it}
    gap = {room["name"]: room["gap"] for room in data["rooms"]}
    buckets = {}
    for _, _, place, _, number, day, start in sorted(waiting):
        series = data["series"][place]
        room, used = series["room"], taken[series["room"]]
        begin = number * 1440 + int(start[:2]) * 60 + int(start[3:])
        end = begin + series["minutes"]
        blockers = {used[minute] for minute in range(begin - gap[room], end + gap[room]) if minute in used}
        if not blockers:
            used.update(dict.fromkeys(range(begin, end), (begin, series["id"])))
        buckets.setdefault((begin, room), []).append({
            "date": day, "start": start, "room": room, "series": series["id"],
            "granted": not blockers, "blocked_by": min(blockers)[1] if blockers else None,
        })
    return [row for key in sorted(buckets) for row in buckets[key]]


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"

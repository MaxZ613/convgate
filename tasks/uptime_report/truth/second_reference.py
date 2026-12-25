"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

It works on sets of single minutes, each one a (date, minute of the day) turned into a plain number.
"""
import calendar
import json
from collections import Counter
from datetime import date


def _number(text):
    """Minutes since the start of the calendar."""
    day, clock = text.split(" ")
    return date.fromisoformat(day).toordinal() * 1440 + int(clock[:2]) * 60 + int(clock[3:])


def _incidents(data):
    """The incidents as (first minute, last minute)."""
    seen = {}
    for report in data["reports"]:
        minutes = range(_number(report["start"]), _number(report["end"]) + 1)
        seen.setdefault(report["probe"], set()).update(minutes)
    votes = Counter()
    for minutes in seen.values():
        votes.update(minutes)
    bad = sorted(minute for minute, number in votes.items() if number >= data["quorum"])
    if not bad:
        return []
    # An incident ends before every jump that leaves out more than join_gap minutes.
    jumps = [i for i in range(1, len(bad)) if bad[i] - bad[i - 1] - 1 > data["join_gap"]]
    pairs = zip([0, *jumps], [*jumps, len(bad)])
    found = [(bad[a], bad[b - 1]) for a, b in pairs]
    return [(first, last) for first, last in found if len(range(first, last + 1)) >= data["min_length"]]


def _share(good, service):
    """The largest whole number of thousandths of a percent that is not above good / service."""
    if service == 0:
        return None
    whole, rest = divmod(good, service)
    for _ in range(5):
        digit, rest = divmod(rest * 10, service)
        whole = whole * 10 + digit
    return whole


def reference(data):
    incidents = _incidents(data)
    down = {minute for first, last in incidents for minute in range(first, last + 1)}
    planned = set()
    for window in data["maintenance"]:
        if _number(window["announced"]) + 60 * data["notice"] <= _number(window["start"]):
            planned |= set(range(_number(window["start"]), _number(window["end"])))

    index = int(data["first_month"][:4]) * 12 + int(data["first_month"][5:]) - 1
    rows, service, good = [], 0, 0
    for place in range(index, index + data["months"]):
        year, month = place // 12, place % 12 + 1
        begin = date(year, month, 1).toordinal() * 1440
        minutes = range(begin, begin + 1440 * calendar.monthrange(year, month)[1])
        excused = set(sorted(m for m in planned if m in minutes)[: data["allowance"]])
        lost = sum(m in minutes for m in down - excused)
        in_service = len(minutes) - len(excused)
        rows.append({
            "month": "%04d-%02d" % (year, month),
            "incidents": len([first for first, _ in incidents if first in minutes]),
            "excused": len(excused),
            "down": lost,
            "availability": _share(in_service - lost, in_service),
        })
        service += in_service
        good += in_service - lost
    return {"months": rows, "overall": _share(good, service)}


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"

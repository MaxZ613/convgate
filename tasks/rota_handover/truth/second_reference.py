"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Times become minutes. The queue is replaced by who had a turn longest ago, and the rota by the question "who is on call at
this minute?", asked once between any two moments at which the answer could change.
"""
import json
from datetime import date

DAY = 1440


def _minute(text):
    day, _, clock = text.partition("T")
    hours, minutes = clock.split(":")
    return date.fromisoformat(day).toordinal() * DAY + int(hours) * 60 + int(minutes)


def _text(minute):
    day, rest = divmod(minute, DAY)
    return f"{date.fromordinal(day).isoformat()}T{rest // 60:02}:{rest % 60:02}"


def _plan(data, origin, length):
    off = [(entry["person"], date.fromisoformat(entry["date"]).toordinal() * DAY) for entry in data["days_off"]]

    def busy(turn):
        start = origin + (turn - 1) * length
        return {person for person, midnight in off if midnight < start + length and start < midnight + DAY}

    away = {turn: busy(turn) for turn in range(1, data["turns"] + 1)}
    latest = {person: place - len(data["people"]) for place, person in enumerate(data["people"])}  # all below 1
    rota = {0: None}
    for turn in away:
        able = set(data["people"]) - away[turn] - {rota[turn - 1]}
        rota[turn] = min(able, key=latest.get, default=None)
        if able:
            latest[rota[turn]] = turn
    for a, b in data["swaps"]:
        if rota[a] not in away[b] and rota[b] not in away[a]:
            rota |= {a: rota[b], b: rota[a]}
    return rota


def reference(data):
    origin = _minute(data["first_day"] + "T" + data["handover"])
    length = data["turn_days"] * DAY
    rota = _plan(data, origin, length)
    covers = [(_minute(cover["start"]), _minute(cover["end"]), cover["person"]) for cover in data["covers"]]
    start, end = _minute(data["report"]["start"]), _minute(data["report"]["end"])

    def on_call(minute):
        for a, b, person in reversed(covers):
            if a <= minute < b:
                return person
        return rota[(minute - origin) // length + 1]

    moments = {start, end, *range(origin, end, length), *(moment for a, b, _ in covers for moment in (a, b))}
    moments = sorted(moment for moment in moments if start <= moment <= end)
    changes = [m for m in moments[:-1] if m == start or on_call(m) != on_call(m - 1)] + [end]

    earned = {person: 0 for person in data["people"]}
    stretches = []
    for a, b in zip(changes, changes[1:]):
        person = on_call(a)
        stretches.append({"start": _text(a), "end": _text(b), "person": person})
        if person is not None:
            counted = b - a + _weekend_minutes_before(b) - _weekend_minutes_before(a)
            earned[person] += (counted + 59) // 60

    table = []
    while earned:
        best = max(earned, key=earned.get)  # the first of them, in the order of people
        table.append({"person": best, "points": earned.pop(best)})
    return {"stretches": stretches, "points": table}


def _weekend_minutes_before(minute):
    """Counted from a Monday at 00:00: day number 1 was a Monday."""
    weeks, rest = divmod(minute - DAY, 7 * DAY)
    return weeks * 2 * DAY + max(0, rest - 5 * DAY)


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"

"""Start from the list of turns as datetime intervals, splice each cover into it, merge, then add up per day."""

from collections import Counter, deque
from datetime import date, datetime, timedelta
from fractions import Fraction
from math import ceil

ONE_DAY = timedelta(days=1)


def days_touched(start, end):
    day = start.date()
    while datetime(day.year, day.month, day.day) < end:
        yield day
        day += ONE_DAY


def splice(intervals, start, end, person):
    result = []
    for s, e, p in intervals:
        if s < start:
            result.append((s, min(e, start), p))
        if e > end:
            result.append((max(s, end), e, p))
    result.append((start, end, person))
    return sorted(result, key=lambda interval: interval[0])


def points_for(start, end):
    hours = Fraction(0)
    for day in days_touched(start, end):
        midnight = datetime(day.year, day.month, day.day)
        part = min(end, midnight + ONE_DAY) - max(start, midnight)
        hours += Fraction(part // timedelta(minutes=1), 60) * (2 if day.isoweekday() > 5 else 1)
    return ceil(hours)


def solve(data):
    off = {(o["person"], date.fromisoformat(o["date"])) for o in data["days_off"]}
    start = datetime.fromisoformat(data["first_day"] + " " + data["handover"])
    turns = []
    for _ in range(data["turns"]):
        end = start + timedelta(hours=24 * data["turn_days"])
        turns.append((start, end))
        start = end

    def is_free(person, turn):
        return not any((person, day) in off for day in days_touched(*turns[turn]))

    queue = deque(data["people"])
    on_turn = []
    previous = None
    for number in range(len(turns)):
        chosen = next((p for p in queue if p != previous and is_free(p, number)), None)
        if chosen is not None:
            queue.remove(chosen)
            queue.append(chosen)
        on_turn.append(chosen)
        previous = chosen

    for first, second in data["swaps"]:
        one, two = on_turn[first - 1], on_turn[second - 1]
        if one is not None and not is_free(one, second - 1):
            continue
        if two is not None and not is_free(two, first - 1):
            continue
        on_turn[first - 1], on_turn[second - 1] = two, one

    intervals = [(s, e, p) for (s, e), p in zip(turns, on_turn)]
    for cover in data["covers"]:
        s, e = datetime.fromisoformat(cover["start"]), datetime.fromisoformat(cover["end"])
        intervals = splice(intervals, s, e, cover["person"])

    report_start = datetime.fromisoformat(data["report"]["start"])
    report_end = datetime.fromisoformat(data["report"]["end"])
    merged = []
    for s, e, person in intervals:
        s, e = max(s, report_start), min(e, report_end)
        if s >= e:
            continue
        if merged and merged[-1][2] == person:
            merged[-1][1] = e
        else:
            merged.append([s, e, person])

    totals = Counter()
    for s, e, person in merged:
        totals[person] += points_for(s, e)
    ranked = sorted(data["people"], key=lambda p: totals[p], reverse=True)
    layout = "%Y-%m-%dT%H:%M"
    return {
        "stretches": [{"start": s.strftime(layout), "end": e.strftime(layout), "person": p} for s, e, p in merged],
        "points": [{"person": p, "points": totals[p]} for p in ranked],
    }

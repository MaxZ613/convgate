"""Sorts and groups the readings, then runs separate stages for values, filling, alarm and summary."""
import math
from fractions import Fraction
from itertools import groupby
from operator import itemgetter
from statistics import median_low


def usable(readings):
    """The reading that counts for each time, suspect ones left out."""
    ordered = sorted(readings, key=lambda r: (r["time"], -r["received"]))
    for _, same_time in groupby(ordered, key=itemgetter("time")):
        chosen = next(same_time)
        if not chosen["suspect"]:
            yield chosen


def fill(values, limit):
    result = []
    last_measured = None
    for index, value in enumerate(values):
        if value is not None:
            last_measured = index
        elif last_measured is not None and index - last_measured <= limit:
            value = values[last_measured]
        result.append(value)
    return result


def alarms(values, on, off):
    state = False
    for value in values:
        if value is not None:
            if value >= on:
                state = True
            elif value < off:
                state = False
        yield state


def solve(data):
    start, width, count = data["start"], data["width"], data["count"]
    groups = {}
    for reading in usable(data["readings"]):
        label = start + math.ceil(Fraction(reading["time"] - start, width)) * width
        groups.setdefault(label, []).append(reading["value"])

    labels = [start + width * n for n in range(1, count + 1)]
    medians = [median_low(groups[label]) if label in groups else None for label in labels]
    values = fill(medians, data["max_fill"])
    states = alarms(values, data["alarm_on"], data["alarm_off"])

    known = sorted(value for value in medians if value is not None)
    position = math.ceil(Fraction(data["percentile"] * len(known), 100))
    return {
        "intervals": [
            {"label": label, "readings": len(groups.get(label, ())), "value": value, "alarm": state}
            for label, value, state in zip(labels, values, states)
        ],
        "summary": known[position - 1] if known else None,
    }

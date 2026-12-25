"""The edge grader's inputs: the edges spec.md names, written from the spec alone before any wrong solution existed.

Edges:
- a reading at start, which is in no interval, and one a second later
- a reading at the end of the last interval, and one a second later
- a reading at the end of an inner interval, and one a second later
- readings with the same time: the highest received wins, wherever it is in the list
- the same time and the same received: the first in the list wins
- the winning reading is suspect, so none of that time is left
- a suspect reading that loses to a good one
- an interval in which every reading is suspect
- an even number of readings with two different middle values
- a gap of exactly max_fill intervals, and one longer than max_fill
- max_fill 0 with a gap
- intervals without readings before the first one that has some
- a value equal to alarm_on, and one just below it while the alarm is off
- a value equal to alarm_off while the alarm is on, and one just below it
- alarm_on equal to alarm_off
- an interval without a value while the alarm is on
- a percentile position that is a whole number, and one that is not
- percentile 1, and percentile 100
- a filled interval whose value would change the summary if it counted
- no readings, and readings that are all outside the intervals
- width 1
- one interval
- negative values
- 100 intervals
- times at 0 and at 2000000000
"""
LATEST = 2 * 10**9


def generate(rng):
    """One input. `rng` is a random.Random."""
    width = rng.choice([1, 2, 10, 60, 60, 3600, 86400])
    count = rng.choice([1, 3, 6, 6, 8, 10, 12, 100])
    start = rng.choice([0, 1000, 1000, rng.randint(0, 10**6), LATEST - width * count])
    max_fill = rng.choice([0, 1, 1, 2, 2, 3, 100])
    alarm_off = rng.choice([-5, 0, 20, 30])
    alarm_on = alarm_off + rng.choice([0, 0, 1, 5, 10])
    data = {
        "readings": [],
        "start": start,
        "width": width,
        "count": count,
        "max_fill": max_fill,
        "percentile": rng.choice([1, 100, 50, 50, 25, 75, 20, 90, rng.randint(1, 100)]),
        "alarm_on": alarm_on,
        "alarm_off": alarm_off,
    }
    kind = rng.random()
    if kind < 0.04:
        return data

    def value():
        near = [alarm_on, alarm_on - 1, alarm_off, alarm_off - 1, alarm_on + 3]
        return rng.choice([*near, rng.randint(alarm_off - 9, alarm_on + 9)])

    end = start + width * count
    readings = []
    if kind > 0.1:  # otherwise every reading is outside
        n = rng.choice([0, 0, 1, 2])
        while n < count and len(readings) < 150:
            readings += _interval(rng, start + n * width, width, value)
            n += rng.choice([1, 1, 1, 2, max_fill + 1, max_fill + 2])
    for time in start, start + 1, end, end + 1:
        inside = start < time <= end
        if time <= LATEST and rng.random() < 0.5 and (kind > 0.1 or not inside):
            readings.append(_reading(rng, time, value()))
    rng.shuffle(readings)
    data["readings"] = readings
    return data


def _interval(rng, before, width, value):
    """The readings of the interval that begins after the second `before`."""
    readings = []
    suspect = rng.random() < 0.15
    for _ in range(rng.choice([1, 1, 2, 2, 3, 4])):
        time = before + rng.choice([1, width, rng.randint(1, width)])
        readings.append(_reading(rng, time, value(), suspect))
    if rng.random() < 0.3:  # sent again: later, at the same moment or before, perhaps with a new mark
        old = rng.choice(readings)
        received = max(old["time"], min(LATEST, old["received"] + rng.choice([-5, 0, 0, 1, 40])))
        again = {**old, "received": received, "value": value(), "suspect": rng.random() < 0.4}
        readings.append(again)
        if rng.random() < 0.3:
            old["suspect"] = not again["suspect"]
    return readings


def _reading(rng, time, value, suspect=False):
    received = min(LATEST, time + rng.choice([0, 1, 5, 300]))
    return {"time": time, "received": received, "value": value, "suspect": suspect}

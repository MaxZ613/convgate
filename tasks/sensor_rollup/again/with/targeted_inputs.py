"""Inputs for sensor_rollup with readings on interval ends, resends, gaps and values on the alarm limits."""

LATEST, LARGEST = 2 * 10**9, 10**6
# Pairs (number of intervals with readings, percentile) whose position is a whole number.
WHOLE = [(20, 55), (25, 28), (25, 56), (50, 14), (50, 28), (20, 35), (25, 44), (40, 55)]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.07:
        full, percentile = rng.choice(WHOLE)
        layout = [True] * full
        if rng.random() < 0.5:
            layout.insert(rng.randrange(full + 1), False)
        max_fill, most = rng.randint(0, 2), 2
    else:
        max_fill = rng.choice([0, 1, 1, 1, 2, 2, 3])
        layout, most = _layout(rng, max_fill, long=kind > 0.95), 4
        percentile = _percentile(rng, sum(layout))
        if rng.random() < 0.03:
            max_fill = 100
    count = len(layout)
    width = rng.choice([1, 2, 3, 5, 7, 10, 10, 60, 60, 100, 600, 3600, 86400])
    start = rng.choice([0, rng.randint(1, 50), rng.randint(1, 5000), rng.randint(1, 5000), rng.randint(1, 10**6),
                        LATEST - width * count - 5 * width - 1000])
    alarm_off = rng.choice([0, 0, 1, 10, 50, rng.randint(-60, 60), rng.randint(-900_000, 900_000)])
    alarm_on = alarm_off + rng.choice([0, 1, 2, 4, 6, 10, 20])

    groups = {}
    for i, full in enumerate(layout):
        first = start + i * width + 1
        if full:
            size = min(width, rng.choice([1, 1, 2, 2, 3, 4][:most + 2]))
            times = _times(rng, first, width, size)
            for time, value in zip(times, _values(rng, _target(rng, alarm_off, alarm_on), len(times))):
                groups[time] = _resent(rng, time, value, False, width)
        if rng.random() < (0.12 if full else 0.3):
            time = rng.choice([first, first + width - 1, rng.randint(first, first + width - 1)])
            if time not in groups:
                groups[time] = _resent(rng, time, _target(rng, alarm_off, alarm_on), True, width)
    end = start + width * count
    for time in (start, start - rng.randint(1, 2 * width), end + 1, end + rng.randint(1, 2 * width)):
        if time >= 0 and rng.random() < 0.4:
            groups[time] = _resent(rng, time, _target(rng, alarm_off, alarm_on), False, width)

    readings = [reading for group in groups.values() for reading in group]
    if rng.random() < 0.01:
        readings = []
    return {
        "readings": _mixed(rng, readings)[:200],
        "start": start, "width": width, "count": count,
        "max_fill": max_fill, "percentile": percentile,
        "alarm_on": alarm_on, "alarm_off": alarm_off,
    }


def _layout(rng, max_fill, long):
    """Which intervals get readings: runs of them, with gaps about as long as may be filled."""
    layout = [False] * rng.choice([0, 0, 1, 2])
    for _ in range(rng.randint(8, 14) if long else rng.randint(2, 4)):
        layout += [True] * rng.choice([1, 2, 2, 3])
        layout += [False] * max(1, max_fill + rng.choice([-1, 0, 1, 1, 2]))
    if rng.random() < 0.4:
        layout.append(True)
    return layout[:100]


def _percentile(rng, full):
    whole = [p for p in range(1, 101) if p * full % 100 == 0]
    return rng.choice([rng.choice(whole), rng.randint(1, 100), rng.randint(1, 100), rng.randint(20, 80), 50, 1, 100])


def _times(rng, first, width, size):
    """Different seconds of one interval, often its first or its last."""
    times = set()
    if rng.random() < 0.6:
        times.add(first + width - 1)
    if len(times) < size and rng.random() < 0.4:
        times.add(first)
    while len(times) < size:
        times.add(rng.randint(first, first + width - 1))
    return rng.sample(sorted(times), len(times))


def _target(rng, off, on):
    return rng.choice([off - 1, off, off, on - 1, on, on, on + 1, rng.randint(off, on), 0,
                       off - rng.randint(1, 30), on + rng.randint(1, 30), rng.randint(off - 40, on + 40)])


def _values(rng, middle, size):
    """`size` values around `middle`, unevenly spread."""
    lower = (size - 1) // 2
    values = [middle] + [middle - rng.randint(1, 15) for _ in range(lower)]
    values += [middle + rng.randint(1, 60) for _ in range(size - 1 - lower)]
    rng.shuffle(values)
    return values


def _resent(rng, time, value, suspect, width):
    """The reading at one time and perhaps older or equally old copies; the one to use comes first."""
    received = time + rng.choice([0, 1, 2, rng.randint(0, 30), rng.randint(0, 3 * width)])
    group = [_reading(time, received, value, suspect)]
    if rng.random() < 0.3:
        for _ in range(rng.choice([1, 1, 2])):
            again = received if rng.random() < 0.4 else rng.randint(time, received)
            other = value + rng.choice([-25, -3, -1, 1, 3, 25])
            group.append(_reading(time, again, other, not suspect if rng.random() < 0.4 else suspect))
    return group


def _reading(time, received, value, suspect):
    return {"time": time, "received": received, "value": max(-LARGEST, min(LARGEST, value)), "suspect": suspect}


def _mixed(rng, readings):
    """A new order in which readings with the same time and received keep theirs."""
    places = {}
    for reading in readings:
        places.setdefault((reading["time"], reading["received"]), []).append(reading)
    mixed = rng.sample(readings, len(readings))
    turn = {key: iter(group) for key, group in places.items()}
    return [next(turn[reading["time"], reading["received"]]) for reading in mixed]

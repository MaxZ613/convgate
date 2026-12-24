"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""

LAST = 2_000_000_000  # the largest time an input may hold
LIMIT = 1_000_000  # the largest value or alarm limit, in size


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _resends, _resends, _gaps, _gaps, _series, _extreme])(rng)


def _input(rng, readings, start, width, count, **fields):
    rng.shuffle(readings)
    off = rng.randint(-3, 4)
    data = {
        "readings": readings, "start": start, "width": width, "count": count,
        "max_fill": rng.randint(0, 3), "percentile": rng.choice([1, 10, 25, 50, 50, 75, 90, 95, 100, rng.randint(1, 100)]),
        "alarm_on": off + rng.choice([0, 1, 2, 3, 4]), "alarm_off": off,
    }
    return data | fields


def _reading(rng, time, value=None, suspect=0.15):
    return {
        "time": time,
        "received": time + rng.choice([0, 1, 1, 2, 5]),
        "value": rng.randint(-5, 8) if value is None else value,
        "suspect": rng.random() < suspect,
    }


def _time(rng, start, width, count):
    """Half the time the first or last second of an interval, or just outside all of them."""
    edge = start + width * rng.randint(0, count)
    time = edge + rng.choice([-1, 0, 0, 1]) if rng.random() < 0.5 else rng.randint(start, start + width * count + 2)
    return max(0, time)


def _mixed(rng):
    """A bit of everything."""
    start, width, count = rng.choice([0, 1, 60, 1000]), rng.randint(1, 10), rng.randint(1, 8)
    readings = [_reading(rng, _time(rng, start, width, count)) for _ in range(rng.randint(0, 20))]
    return _input(rng, readings, start, width, count)


def _resends(rng):
    """Two to four readings for most times, often received together, and suspect ones among them."""
    start, width, count = rng.choice([0, 100, 5000]), rng.randint(2, 6), rng.randint(1, 5)
    readings = []
    for _ in range(rng.randint(1, 8)):
        time = _time(rng, start, width, count)
        arrivals = [time + rng.randint(0, 2) for _ in range(rng.randint(1, 4))]
        readings += [_reading(rng, time, suspect=0.35) | {"received": received} for received in arrivals]
    return _input(rng, readings, start, width, count)


def _gaps(rng):
    """Runs of empty intervals around the fill limit, with values around the alarm limits on both sides of a run."""
    start, width, max_fill = rng.randint(0, 50), rng.randint(1, 60), rng.randint(0, 4)
    off = rng.randint(-3, 3)
    on = off + rng.randint(0, 4)
    readings, place = [], rng.choice([0, 0, 1, 2])
    for _ in range(rng.randint(2, 6)):
        for _ in range(rng.choice([1, 1, 2])):
            time = start + width * place + rng.randint(1, width)
            value = rng.choice([on, on + 2, off, off - 1, (on + off) // 2])
            readings.append(_reading(rng, time, value, suspect=0.08))
        place += 1 + rng.choice([0, 0, max_fill, max_fill + 1, max_fill + 2, rng.randint(0, 5)])
    count = place + rng.choice([-1, 0, 1, 3])
    return _input(rng, readings, start, width, max(1, count), max_fill=max_fill, alarm_on=on, alarm_off=off)


def _series(rng):
    """Many intervals with different values, for the summary."""
    start, width, count = rng.randint(0, 10_000), rng.choice([1, 7, 60, 300]), rng.randint(5, 60)
    span = width * count
    readings = [_reading(rng, start + rng.randint(0, span), rng.randint(-50, 50), 0.05) for _ in range(rng.randint(5, 90))]
    return _input(rng, readings, start, width, count, alarm_on=20, alarm_off=rng.choice([20, 0, -10]))


def _extreme(rng):
    """The biggest sizes and numbers the spec allows, and sometimes no readings at all."""
    width, count = rng.choice([1, 3600, 86400]), rng.choice([1, 50, 100])
    start = rng.choice([0, LAST - 500, LAST - 86400 * 3, LAST])
    readings = []
    for _ in range(rng.choice([0, 1, 30, 200])):
        time = min(LAST, max(0, start + rng.randint(-2, min(width * count + 2, 300_000))))
        value = rng.choice([-LIMIT, LIMIT, 0, rng.randint(-LIMIT, LIMIT)])
        readings.append(_reading(rng, time, value) | {"received": min(LAST, time + rng.randint(0, 86400))})
    off = rng.choice([-LIMIT, 0, LIMIT])
    return _input(rng, readings, start, width, count, max_fill=rng.choice([0, 1, 100]),
                  alarm_on=rng.choice([off, LIMIT]), alarm_off=off)

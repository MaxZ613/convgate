"""Allowed inputs for sensor_rollup."""
from math import ceil

LATEST = 2 * 10**9

# (percentile, number of values): the position percentile * n / 100 is a whole number, for a longer series.
INEXACT = [(p, n) for n in range(10, 61) for p in range(1, 101) if ceil(p / 100 * n) != -(-p * n // 100)]


def generate(rng):
    kind = rng.random()
    if kind < 0.03:
        return _series(rng, [0] * rng.randint(1, 6), rng.randint(0, 3), rng.randint(1, 100))
    if kind < 0.11:
        percentile, n = rng.choice(INEXACT)
        sizes = [1] * n + [0] * rng.randint(0, 4)
        rng.shuffle(sizes)
        return _series(rng, sizes, rng.randint(0, 2), percentile, spread=200)
    max_fill = rng.choice((0, 1, 1, 2, 2, 3))
    return _series(rng, _sizes(rng, max_fill), max_fill, _percentile(rng))


def _percentile(rng):
    if rng.random() < 0.5:
        return rng.choice((10, 20, 25, 40, 50, 50, 60, 75, 80, 100))
    return rng.randint(1, 100)


def _sizes(rng, max_fill):
    """Readings per interval: groups of intervals with readings, between them gaps about as long as max_fill."""
    sizes = [0] * rng.choice((0, 0, 1, 2))
    for _ in range(rng.choice((1, 2, 3, 3, 4))):
        sizes += [rng.choice((1, 1, 2, 2, 3, 4, 4, 6)) for _ in range(rng.randint(1, 3))]
        sizes += [0] * rng.choice((0, max_fill, max_fill + 1, max_fill + 2))
    return sizes


def _series(rng, sizes, max_fill, percentile, spread=12):
    width = rng.choice((rng.randint(1, 12), rng.randint(7, 90), 60, 600, 3600, rng.randint(1000, 86400)))
    start = rng.choice((0, rng.randint(1, 200), rng.randint(0, 100_000), rng.randint(10**9, 17 * 10**8)))
    middle = rng.choice((0, 0, rng.randint(-50, 100)))
    alarm_off = middle - rng.randint(0, 3)
    alarm_on = middle + rng.choice((0, 1, 2, 4))
    near = (alarm_off - 1, alarm_off, alarm_on - 1, alarm_on)

    def value():
        return rng.choice(near) if rng.random() < 0.45 else rng.randint(middle - spread, middle + spread)

    readings, end = [], start + width * len(sizes)
    for i, size in enumerate(sizes):
        first, last = start + i * width + 1, start + (i + 1) * width
        times = {last} if size and rng.random() < 0.6 else set()
        if len(times) < size and rng.random() < 0.5:
            times.add(first)
        while len(times) < min(size, width):
            times.add(rng.randint(first, last))
        if not size and rng.random() < 0.25:
            readings += _sent(rng, rng.choice((first, last)), value, hidden=True)
        for time in sorted(times):
            readings += _sent(rng, time, value, hidden=False)
        if size and size < width and rng.random() < 0.15:
            time = rng.randint(first, last)
            if time not in times:
                readings += _sent(rng, time, value, hidden=True)
    for time in (start, start - 1, end + 1, end + width):
        if time >= 0 and rng.random() < 0.35:
            readings += _sent(rng, time, value, hidden=False)
    rng.shuffle(readings)
    return {
        "readings": readings[:200], "start": start, "width": width, "count": len(sizes), "max_fill": max_fill,
        "percentile": percentile, "alarm_on": alarm_on, "alarm_off": alarm_off,
    }


def _sent(rng, time, value, hidden):
    """A reading and perhaps resent ones of the same time. If `hidden`, the one received last is suspect."""
    received = time + rng.choice((0, 1, rng.randint(0, 60), rng.randint(0, 5000)))
    group = [_reading(time, received, value(), hidden)]
    if rng.random() < (0.6 if hidden else 0.25):
        for _ in range(rng.choice((1, 1, 2))):
            at = received if rng.random() < 0.4 else rng.randint(time, received)
            group.append(_reading(time, at, value(), not hidden and rng.random() < 0.5))
    return group


def _reading(time, received, value, suspect):
    return {"time": time, "received": received, "value": value, "suspect": suspect}

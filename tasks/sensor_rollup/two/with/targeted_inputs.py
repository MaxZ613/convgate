"""Small inputs with readings at interval ends, resends, gaps about as long as max_fill and values at the alarm limits."""
import math

LATEST, LARGEST = 2 * 10**9, 10**6


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.08
    measured = rng.choice((20, 25, 40, 50)) if large else rng.choice((1, 2, 3, 4, 4, 5, 5, 5, 6, 7, 8, 10, 10))
    max_fill = rng.choice((0, 1, 1, 2, 2, 3))
    layout = _layout(rng, measured, max_fill, 0.15 if large else 0.35)
    count = len(layout)
    width = rng.choice((1, 2, 7, 10, 60, 60, 100, 600, 600, 3600, 86400))
    start = _start(rng, width * count)
    alarm_off = rng.choice((0, 0, 1, -5, rng.randint(-30, 60)))
    alarm_on = alarm_off + rng.choice((0, 1, 2, 3, 10, 30))

    def value():
        if rng.random() < 0.4:
            return rng.choice((alarm_on, alarm_on, alarm_off, alarm_off, alarm_on - 1, alarm_off - 1, alarm_on + 1, 0))
        return rng.randint(alarm_off - 40, alarm_on + 40)

    def wild():
        return rng.choice((alarm_on + 100, alarm_off - 100, value()))

    readings = []
    for i, has_readings in enumerate(layout):
        begin = start + i * width
        if has_readings:
            many = rng.choice((1, 1, 2)) if large else rng.choice((1, 1, 2, 2, 3, 4))
            times = _times(rng, begin, width, many + (rng.random() < 0.25))
            for n, time in enumerate(times):
                readings += _sent(rng, time, width, value, wild, suspect=n >= many)
        elif rng.random() < 0.4:
            readings += _sent(rng, _times(rng, begin, width, 1)[0], width, value, wild, suspect=True)
    end = start + width * count
    outside = [start, start, start - rng.randint(1, width), start - rng.randint(1, 3 * width), end + 1, end + 1,
               end + rng.randint(1, width), end + rng.randint(1, 3 * width)]
    for time in set(rng.sample(outside, rng.randint(1, 4))):
        if 0 <= time <= LATEST - 4 * width - 10:
            readings.append(_reading(time, time + rng.randint(0, 5), wild(), False))
    rng.shuffle(readings)
    return {
        "readings": readings[:200],
        "start": start,
        "width": width,
        "count": count,
        "max_fill": max_fill,
        "percentile": _percentile(rng, measured),
        "alarm_on": alarm_on,
        "alarm_off": alarm_off,
    }


def _layout(rng, measured, max_fill, gaps):
    """Whether each interval is to have readings."""
    def gap():
        return [False] * max(1, max_fill + rng.choice((-1, 0, 1, 1, 2)))

    layout = gap() if rng.random() < 0.5 else []
    for n in range(measured):
        layout.append(True)
        if rng.random() < gaps:
            layout += gap()
    return layout[:100]


def _start(rng, length):
    kind = rng.random()
    if kind < 0.1:
        return 0
    if kind < 0.2:
        return LATEST - 5 * length - rng.randint(1000, 10**6)
    return rng.randint(1, 100_000)


def _times(rng, begin, width, many):
    """Different seconds of one interval, often its last or its first."""
    times = []
    if rng.random() < 0.6:
        times.append(begin + width)
    if rng.random() < 0.35:
        times.append(begin + 1)
    times += [begin + rng.randint(1, width) for _ in range(many)]
    return list(dict.fromkeys(times))[:many]


def _sent(rng, time, width, value, wild, suspect):
    """All readings with one time."""
    received = time + rng.choice((0, 1, 2, rng.randint(0, 2 * width)))
    sent = [_reading(time, received, value(), suspect)]
    if rng.random() < 0.4 or suspect and rng.random() < 0.5:
        for _ in range(rng.choice((1, 1, 2))):
            later = received + rng.choice((0, 0, 1, 3))
            if suspect or rng.random() < 0.7:
                sent[0]["received"] = max(sent[0]["received"], later)
                sent.append(_reading(time, received, wild(), not suspect and rng.random() < 0.4))
            else:
                sent.append(_reading(time, later, value(), rng.random() < 0.2))
    return sent


def _reading(time, received, value, suspect):
    return {"time": time, "received": received, "value": value, "suspect": suspect}


def _percentile(rng, n):
    whole = [p for p in range(1, 100) if p * n % 100 == 0]
    inexact = [p for p in whole if math.ceil(p / 100 * n) != p * n // 100]
    kind = rng.random()
    if inexact and kind < 0.4:
        return rng.choice(inexact)
    if whole and kind < 0.75:
        return rng.choice(whole)
    return rng.choice((1, 50, 90, 99, 100, rng.randint(1, 100), rng.randint(1, 100)))

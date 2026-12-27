"""Inputs aimed at the rules of spec.md. Every choice goes through `rng`."""
import math

LATEST, LARGEST = 2 * 10**9, 10**6
WIDTHS = (1, 2, 3, 5, 10, 10, 60, 60, 600, 3600, 86400)
# Percentiles, for each number of intervals with readings: WHOLE has those where `percentile * n / 100` is a whole number, ASTRAY
# those of them where it is not one in floating point.
WHOLE = {n: [p for p in range(1, 101) if p * n % 100 == 0] for n in range(1, 101)}
ASTRAY = {n: [p for p in WHOLE[n] if math.ceil(p / 100 * n) != p * n // 100] for n in WHOLE}
LARGE = [n for n in ASTRAY if ASTRAY[n]]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    max_fill = rng.choice((0, 1, 1, 2, 2, 3, 4))
    roll = rng.random()
    if roll < 0.08:
        plan = _plan(rng, rng.randint(0, 2), max_fill)[:rng.randint(1, 3)] or [False]
    elif roll < 0.88:
        plan = _plan(rng, rng.randint(4, 10), max_fill)[:30]
    else:
        plan = _plan(rng, rng.choice(LARGE), max_fill)
        while len(plan) > 100:
            plan.remove(False)
    count, width = len(plan), rng.choice(WIDTHS)
    span = count * width
    start = rng.choice((0, 1, width, rng.randint(0, 200), rng.randint(0, 200), 1000, rng.randint(0, 10**6),
                        rng.randint(0, 10**6), 1_700_000_000, LATEST - span - rng.randint(0, 5)))

    unit = rng.choice((1, 1, 1, 1, 1000))
    alarm_off = rng.randint(-12, 25) * unit
    alarm_on = alarm_off + rng.choice((0, 1, 4, 8, 12)) * unit
    special = (alarm_on, alarm_on, alarm_on - 1, alarm_off, alarm_off, alarm_off - 1, 0)

    def value():
        if rng.random() < 0.45:
            return rng.choice(special)
        return rng.randint(alarm_off - 12 * unit, alarm_on + 12 * unit)

    def send(time, received, suspect):
        readings.append({"time": time, "received": min(received, LATEST), "value": value(), "suspect": suspect})

    def delay():
        return rng.choice((0, 1, 2, rng.randint(0, 9), rng.randint(0, 2 * width)))

    def resent(time, suspect):
        """Several readings of one time. The one to use has the mark `suspect`."""
        received = time + 1 + delay()
        send(time, received, suspect)
        if rng.random() < 0.7:
            send(time, rng.randint(time, max(time, min(received, LATEST) - 1)), rng.random() < 0.3 or not suspect and rng.random() < 0.3)
        if rng.random() < 0.5:
            send(time, received, not suspect or rng.random() < 0.4)

    readings = []
    crowd = 6 if count <= 30 else 1
    for i, measured in enumerate(plan):
        begin, end = start + i * width, start + (i + 1) * width
        if measured:
            size = min(width, rng.choice((1, 2, 2, 3, 4, crowd)), crowd)
            times = {end} if rng.random() < 0.6 else set()
            if len(times) < size and rng.random() < 0.4:
                times.add(begin + 1)
            while len(times) < size:
                times.add(rng.randint(begin + 1, end))
            for time in sorted(times):
                if rng.random() < 0.25 and count <= 30:
                    resent(time, False)
                else:
                    send(time, time + delay(), False)
        if rng.random() < (0.25 if count <= 30 else 0.1):
            time = rng.choice((end, rng.randint(begin + 1, end)))
            if all(reading["time"] != time for reading in readings):
                if rng.random() < 0.6:
                    resent(time, True)
                else:
                    send(time, time + delay(), True)

    outside = [start, start, start - 1, start - width, start + span + 1, start + span + 1, start + span + width]
    for time in rng.sample(outside, rng.choice((0, 1, 2, 3))):
        if 0 <= time <= LATEST:
            send(time, time + delay(), False)
    rng.shuffle(readings)

    n = max(1, sum(plan))
    percentile = rng.choice((rng.choice(ASTRAY[n] or WHOLE[n]), rng.choice(WHOLE[n]), rng.randint(1, 100),
                             rng.choice((1, 25, 50, 75, 90, 99))))
    return {"readings": readings[:200], "start": start, "width": width, "count": count, "max_fill": max_fill,
            "percentile": percentile, "alarm_on": alarm_on, "alarm_off": alarm_off}


def _plan(rng, measured, max_fill):
    """For each interval whether it has a reading to use. Gaps are about as long as the limit on filling."""
    def gap():
        return [False] * max(1, max_fill + rng.choice((-1, 0, 1, 1, 2)))

    plan = [False] * rng.choice((0, 0, 1, 2))
    for _ in range(measured):
        plan.append(True)
        if rng.random() < (0.35 if measured <= 10 else 0.05):
            plan += gap()
    return plan

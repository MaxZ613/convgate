"""Inputs for sensor_rollup: readings on both sides of interval edges, resent and suspect ones, runs of empty intervals around
`max_fill`, and values at the alarm limits."""


def generate(rng):
    width, count = rng.choice([1, 2, 3, 5, 10, 10, 60, 86400]), rng.choice([1, 3, 5, 7, 9, 12, 16])
    start = rng.choice([0, 7, 100, rng.randrange(10**6), rng.randrange(10**9)])
    end = start + width * count
    max_fill = rng.choice([0, 1, 1, 1, 2, 2, 3])
    off = rng.choice([-3, 0, 2, 50])
    on = off + rng.choice([0, 1, 1, 2, 2, 4])
    values = [on, on, on + 1, on + 3, off, off, off - 1, off - 1, off - 4, (on + off) // 2, 0, -1]
    readings = []

    def add(time):
        received = time + rng.choice([0, 1, 2, 30])
        for n in range(rng.choice([1, 1, 1, 2, 3])):  # resent: received earlier, later or at the same time
            readings.append({"time": time, "received": max(time, received + n * rng.choice([-1, 0, 0, 1, 1])),
                             "value": rng.choice(values), "suspect": rng.random() < 0.25})

    i = rng.choice([0, 1, 1, 2])
    while i < count:
        first, last = start + i * width + 1, start + (i + 1) * width
        for _ in range(rng.choice([1, 1, 2, 2, 3, 4])):
            add(rng.choice([first, last, last, rng.randint(first, last)]))
        i += rng.choice([1, 1, 1, 2, max_fill + 1, max_fill + 2, max_fill + 3])
    for time in start, start - rng.randint(0, 2 * width), end + 1, end + rng.randint(1, 2 * width):
        if rng.random() < 0.4 and time >= 0:
            add(time)
    rng.shuffle(readings)
    if rng.random() < 0.02:
        readings = []
    return {"readings": readings[:120], "start": start, "width": width, "count": count, "max_fill": max_fill,
            "percentile": rng.choice([1, 10, 20, 25, 33, 50, 50, 51, 67, 75, 90, 99, 100, rng.randint(1, 100)]),
            "alarm_on": on, "alarm_off": off}

"""Allowed inputs for irrigation_plan: tight windows, tight limits, storms near off days, equal zones."""

PERCENTS = (35, 55, 57, 70, 75, 83, 90, 93, 107, 110, 115, 121, 133, 140, 150)


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.06:
        days, count = rng.randint(35, 60), rng.randint(9, 20)
    elif kind < 0.16:
        days, count = rng.randint(1, 6), rng.randint(1, 3)
    else:
        days, count = rng.randint(12, 24), rng.randint(4, 8)

    percent = 100 if rng.random() < 0.3 else rng.choice(PERCENTS) if rng.random() < 0.8 else rng.randint(1, 200)
    step = rng.choice((1, 5, 5))
    pool = [step * rng.randint(10 // step, 50 // step) for _ in range(4)] + [rng.choice((20, 50))]
    minutes = [rng.choice(pool) for _ in range(count)]
    times = [-(-m * percent // 100) for m in minutes]

    rain_limit = rng.randint(1, 3) if rng.random() < 0.1 else rng.randint(4, 14)
    rain_delay = rng.choice((0, 1, 1, 2, 2, 2, 3, 3)) if rng.random() < 0.95 else rng.randint(4, 10)
    rain = [rng.randint(1, min(4, rain_limit)) if rng.random() < 0.4 else 0 for _ in range(days)]
    off_days = {day for day in range(1, days + 1) if rng.random() < 0.12}
    for _ in range(max(1, round(days / 9))):
        day = rng.randint(1, days)
        rain[day - 1] = rain_limit if rng.random() < 0.6 else rng.randint(rain_limit, min(100, rain_limit + 15))
        near = rng.random()
        if near < 0.35:
            off_days.add(day)
        elif near < 0.7 and day < days:
            off_days.add(day + 1)
        if rng.random() < 0.4 and day + 1 < days:
            rain[day + rng.randint(0, 1)] = rain_limit
    if rng.random() < 0.4:
        rain[rng.randrange(days)] = rain_limit - 1
    off_days = list(off_days)
    rng.shuffle(off_days)

    per_mm = rng.choice((0, 1, 1, 2, 3, step, step)) if rng.random() < 0.95 else rng.randint(0, 20)
    min_run = rng.choice(times) - per_mm * rng.randint(0, 3) if rng.random() < 0.5 else rng.randint(1, 15)

    window = sum(rng.sample(times, min(count, rng.choice((1, 2, 2, 3)))))
    if rng.random() < 0.2:
        window += rng.randint(-3, 3)
    window = max(1, min(1440, window))
    opens = rng.choice((0, 1440 - window)) if rng.random() < 0.1 else rng.randint(0, 1440 - window)
    opens = min(opens, 1439)
    if rng.random() < 0.35:
        minutes[rng.randrange(count)] = min(600, window * 100 // percent + rng.randint(1, 10))

    flows = [rng.choice((5, 10, 10, 15, 20, 25, rng.randint(1, 30))) for _ in range(count)]
    max_flow = max(max(flows), sum(rng.sample(flows, min(count, rng.randint(1, 3)))))
    names = set()
    while len(names) < count:
        names.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.choice((1, 2, 3, 3, 4, 12)))))
    names = sorted(names)
    rng.shuffle(names)

    latest, longest = rng.choice((1, 3, 6)), rng.choice((1, 3, 4, 7))
    return {
        "rain": rain,
        "off_days": off_days,
        "rain_limit": rain_limit,
        "rain_delay": rain_delay,
        "open": opens,
        "close": opens + window,
        "max_zones": rng.choice((1, 2, 2, 3, 3, 4, 20)),
        "max_flow": max_flow,
        "percent": percent,
        "minutes_per_mm": per_mm,
        "min_run": max(1, min(60, min_run)),
        "zones": [
            {
                "name": names[i],
                "first_due": rng.randint(1, latest),
                "interval": rng.randint(1, longest),
                "minutes": minutes[i],
                "flow": flows[i],
                "covered": rng.random() < 0.3,
            }
            for i in range(count)
        ],
    }

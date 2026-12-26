"""Allowed inputs for irrigation_plan, small enough to read, with a few larger ones."""


def _full(minutes, percent):
    return (minutes * percent + 99) // 100


def _rain(rng, days, limit):
    rain = [rng.randint(1, min(6, limit)) if rng.random() < 0.3 else 0 for _ in range(days)]
    for _ in range(max(1, days // 8)):
        day = rng.randrange(days)
        rain[day] = limit + rng.choice([0, 0, 1, 4])
        if rng.random() < 0.5 and day + 1 < days:
            rain[min(days - 1, day + rng.randint(1, 3))] = limit + rng.choice([0, 0, 2])
    if rng.random() < 0.3:
        rain[rng.randrange(days)] = limit - 1
    return rain


def _off_days(rng, rain, limit):
    days = len(rain)
    off = {day for day in range(1, days + 1) if rng.random() < 0.1}
    for day, amount in enumerate(rain, start=1):
        if amount >= limit:
            if rng.random() < 0.3:
                off.add(day)
            if rng.random() < 0.4:
                off.add(day + rng.randint(1, 2))
    off = [day for day in sorted(off) if day <= days]
    rng.shuffle(off)
    return off


def _zones(rng, count, max_first):
    names = set()
    while len(names) < count:
        names.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.choice([1, 2, 3, 5]))))
    names = sorted(names)
    rng.shuffle(names)
    firsts = [rng.randint(1, max_first) for _ in range(2)]
    zones = []
    for name in names:
        zone = {
            "name": name,
            "first_due": rng.choice(firsts) if rng.random() < 0.8 else rng.randint(1, max_first),
            "interval": rng.choice([1, 2, 2, 3, 3, 4, 5, 7]),
            "minutes": rng.randint(8, 60),
            "flow": rng.randint(3, 30),
            "covered": rng.random() < 0.3,
        }
        if zones and rng.random() < 0.35:
            other = rng.choice(zones)
            zone["minutes"], zone["interval"] = other["minutes"], other["interval"]
        zones.append(zone)
    return zones


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.06
    days = rng.randint(25, 45) if large else rng.randint(7, 15)
    limit = rng.randint(6, 16)
    rain = _rain(rng, days, limit)
    zones = _zones(rng, rng.randint(8, 14) if large else rng.randint(3, 6), 4)
    percent = rng.choice([100, 50, 75, rng.randint(40, 160), rng.randint(40, 160), rng.randint(40, 160)])
    per_mm = rng.choice([0, 1, 1, 2, 2, 3, 4])
    fulls = [_full(zone["minutes"], percent) for zone in zones]

    # min_run: the exact run time of a zone, whole or after some rain, or a small one
    min_run = rng.randint(1, 10)
    if rng.random() < 0.6:
        min_run = rng.choice(sorted(fulls)[:3]) - per_mm * rng.choice([0, 0, *rain])
    min_run = max(1, min(30, min_run))

    # the window: exactly as long as a few runs in a row, or nearly
    some = rng.sample(fulls, rng.randint(1, min(3, len(fulls))))
    if rng.random() < 0.6:
        some[0] = max(fulls)
    window = sum(some) + rng.choice([0, 0, 0, 0, -1, 1, rng.randint(0, 40)])
    window = max(10, min(600, window))
    opens = rng.choice([0, rng.randint(1, 719 - window), rng.randint(1, 719 - window)])

    flows = [zone["flow"] for zone in zones]
    max_flow = max(max(flows), sum(rng.sample(flows, rng.randint(2, 3))))
    return {
        "rain": rain,
        "off_days": _off_days(rng, rain, limit),
        "rain_limit": limit,
        "rain_delay": rng.choice([0, 1, 1, 2, 2, 3]),
        "open": opens,
        "close": opens + window,
        "max_zones": rng.choice([1, 2, 2, 3, 3, 4]),
        "max_flow": max_flow,
        "percent": percent,
        "minutes_per_mm": per_mm,
        "min_run": min_run,
        "zones": zones,
    }

"""generate(rng): one allowed input for irrigation_plan."""
from string import ascii_lowercase

PERCENTS = (100, 100, 100, 50, 50, 55, 70, 75, 90, 110, 110, 115, 130, 140, 150, 33, 101, 200)


def generate(rng):
    percent = rng.choice(PERCENTS)
    zones = _zones(rng)
    dry = [(z["minutes"] * percent + 99) // 100 for z in zones]
    per_mm = rng.choice((0, 1, 1, 2, 2, 3, 3, 5))
    limit = rng.randint(4, 10)
    max_flow = _max_flow(rng, zones)
    window = _window(rng, dry)
    opens = rng.choice((0, 1440 - window, rng.randint(0, 1440 - window), rng.randint(0, 1440 - window)))
    rain, off_days = _weather(rng, limit)
    least = rng.choice(dry) - per_mm * rng.randint(0, 4)
    return {
        "rain": rain,
        "off_days": off_days,
        "rain_limit": limit,
        "rain_delay": rng.choice((0, 1, 1, 2, 2, 3)),
        "open": opens,
        "close": opens + window,
        "max_zones": rng.choice((1, 2, 2, 3, 3, 4)),
        "max_flow": max_flow,
        "percent": percent,
        "minutes_per_mm": per_mm,
        "min_run": max(1, min(60, least if rng.random() < 0.6 else rng.randint(2, 12))),
        "zones": zones,
    }


def _zones(rng):
    count = rng.randint(9, 14) if rng.random() < 0.08 else rng.randint(3, 7)
    names = set()
    while len(names) < count:
        names.add("".join(rng.choice(ascii_lowercase) for _ in range(rng.randint(1, 4))))
    names = sorted(names)
    rng.shuffle(names)
    sizes = [rng.choice((10, 15, 20, 25, 30, 40, 50, 60, rng.randint(8, 60))) for _ in range(4)]
    last_first = rng.choice((1, 2, 3, 5))
    zones = []
    for name in names:
        if zones and rng.random() < 0.2:
            zones.append({**rng.choice(zones), "name": name})  # the same settings under another name
            continue
        zones.append({
            "name": name,
            "first_due": rng.randint(1, last_first),
            "interval": rng.choice((1, 1, 2, 2, 3, 3, 4, 5)),
            "minutes": rng.choice(sizes),
            "flow": rng.choice((5, 10, 10, 15, 20, rng.randint(1, 25))),
            "covered": rng.random() < 0.2,
        })
    return zones


def _max_flow(rng, zones):
    """Often exactly what two or three of the zones draw together."""
    flows = [z["flow"] for z in zones]
    if rng.random() < 0.15:
        return 200
    return max(max(flows), sum(rng.sample(flows, rng.randint(2, 3))))


def _window(rng, dry):
    """Often exactly as long as some of the runs one after the other."""
    window = sum(rng.sample(dry, min(rng.choice((1, 2, 2, 3, 3, 4)), len(dry))))
    if rng.random() < 0.3:
        window += rng.randint(-3, 25)
    return max(5, min(1440, window))


def _weather(rng, limit):
    kind = rng.random()
    days = rng.randint(2, 5) if kind < 0.05 else rng.randint(25, 60) if kind < 0.1 else rng.randint(8, 15)
    rain = [rng.choice((1, 1, 2, 3, rng.randint(1, limit - 1), limit - 1)) if rng.random() < 0.4 else 0 for _ in range(days)]
    off = {day for day in range(1, days + 1) if rng.random() < 0.06}
    for _ in range(rng.choice((0, 1, 1, 2)) + days // 25):
        day = rng.randint(min(3, days), days)
        rain[day - 1] = limit if rng.random() < 0.7 else limit + rng.randint(1, 5)
        near = rng.random()
        if near < 0.3:
            off.add(day)
        if near > 0.2 and near < 0.7 and day < days:
            off.add(min(days, day + rng.randint(1, 2)))
        if rng.random() < 0.3 and day < days:
            rain[day] = limit
    off = sorted(off)
    rng.shuffle(off)
    return rain, off

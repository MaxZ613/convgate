"""Allowed inputs that sit on the limits of the spec: exact fits, equal zones, rain at the limit, stops that meet off days."""


def _base(minutes, percent):
    return (minutes * percent + 99) // 100


def _zones(rng, count, percent, max_flow):
    whole = rng.random() < 0.7  # run times that come out whole, or not
    step = {50: 2, 150: 2, 75: 4, 125: 4, 110: 10, 80: 5, 60: 5}.get(percent, 1) if whole else 1
    names = rng.sample(["a", "b", "ab", "ba", "fern", "lawn", "moss", "roses", "z", "hedge", "pots", "herbs"], 12)
    together = rng.random() < 0.5  # most zones first due on one day
    names += ["zone" + "abcdefgh"[n] for n in range(8)]
    zones = []
    for n in range(count):
        zones.append({
            "name": names[n],
            "first_due": 1 if together and rng.random() < 0.8 else rng.choice([1, 1, 2, 2, 3, 4, 5]),
            "interval": rng.choice([1, 2, 2, 3, 3, 4, 5]),
            "minutes": step * rng.randint(max(1, 8 // step), max(2, 40 // step)),
            "flow": rng.randint(max_flow // 5, max_flow),
            "covered": rng.random() < 0.25,
        })
        if n and rng.random() < 0.45:  # like an earlier zone, in all or in part
            other = rng.choice(zones[:-1])
            same = rng.choice([("minutes", "first_due", "interval", "covered"), ("first_due", "interval"),
                               ("minutes", "first_due")])
            zones[-1].update({key: other[key] for key in same})
            if "minutes" in same and other["minutes"] > 1 and rng.random() < 0.3:
                zones[-1]["minutes"] -= 1
    return zones


def _weather(rng, days, limit, delay):
    rain = []
    for _ in range(days):
        dice = rng.random()
        if dice < 0.10:
            rain.append(limit)
        elif dice < 0.15:
            rain.append(limit + rng.randint(1, 4))
        elif dice < 0.24:
            rain.append(limit - 1)
        elif dice < 0.50:
            rain.append(rng.randint(1, min(3, limit)) if limit > 3 else 0)
        else:
            rain.append(0)
    off = {day for day in range(1, days + 1) if rng.random() < 0.10}
    for day in range(1, days + 1):
        if rain[day - 1] >= limit:
            if rng.random() < 0.35:
                off.add(day)
            if delay and day < days and rng.random() < 0.45:
                off.add(day + rng.randint(1, min(delay, days - day)))
            if delay > 1 and day + 2 <= days and rng.random() < 0.25:
                rain[day + rng.randint(1, min(delay, days - day)) - 1] = limit
    off = list(off)
    rng.shuffle(off)
    return rain, off


def generate(rng):
    large = rng.random() < 0.06
    days = rng.randint(30, 60) if large else rng.randint(9, 18)
    count = rng.randint(8, 20) if large else rng.randint(3, 6)
    percent = rng.choice([100, 100, 50, 150, 200, 75, 110, 125, 80, 60, rng.randint(1, 200), rng.randint(60, 140)])
    max_flow = rng.randint(10, 40)
    zones = _zones(rng, count, percent, max_flow)

    limit, delay = rng.randint(4, 10), rng.choice([0, 1, 1, 2, 2, 3])
    rain, off_days = _weather(rng, days, limit, delay)
    per_mm = rng.choice([0, 1, 1, 1, 2, 2, 3])

    # room for exactly some of the zones together
    if count > 1 and rng.random() < 0.7:
        some = rng.sample(zones, rng.randint(2, min(3, count)))
        max_flow = max(sum(zone["flow"] for zone in some), max(zone["flow"] for zone in zones))
    max_zones = rng.choice([1, 2, 2, 3, 3, 4])

    # a window that some runs, one after the other, fill exactly
    lengths = [_base(zone["minutes"], percent) for zone in zones]
    window = sum(rng.sample(lengths, rng.choice([1, 1, 2, 2, min(3, count)])))
    window = max(window, sorted(lengths)[len(lengths) // 2]) + rng.choice([0, 0, 0, 0, 1, -1])
    window = min(max(window, 1), 1440)
    opens = rng.choice([0, 1440 - window, rng.randint(0, 1440 - window), rng.randint(0, 1440 - window)])
    opens = min(opens, 1439)

    # a shortest run that some zone meets exactly after a little rain
    target = rng.choice(lengths) - per_mm * rng.choice([0, 1, 2, 3, limit - 1, limit])
    min_run = min(max(target if target > 0 else rng.randint(1, 12), 1), 60)
    if min_run > sorted(lengths)[len(lengths) // 3]:
        min_run = min(max(min(lengths) - per_mm * rng.randint(0, 3), 1), 60)
    return {
        "rain": rain, "off_days": off_days, "rain_limit": limit, "rain_delay": delay,
        "open": opens, "close": opens + window, "max_zones": max_zones, "max_flow": max_flow,
        "percent": percent, "minutes_per_mm": per_mm, "min_run": min_run, "zones": zones,
    }

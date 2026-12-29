"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from math import ceil


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _wet, _wet, _full, _full, _full, _short, _short, _extreme])(rng)


def _input(rng, rain, zones, **fields):
    days = len(rain)
    opens = rng.choice([0, 300, 360])
    data = {
        "rain": rain, "off_days": rng.sample(range(1, days + 1), rng.randint(0, days // 4)),
        "rain_limit": rng.randint(4, 8), "rain_delay": rng.randint(0, 3),
        "open": opens, "close": opens + rng.choice([30, 40, 60, 90]), "max_zones": rng.randint(1, 3), "max_flow": 10,
        "percent": rng.choice([50, 75, 100, 100, 110, 125, rng.randint(1, 200)]),
        "minutes_per_mm": rng.randint(0, 3), "min_run": rng.choice([1, 5, 10]), "zones": zones,
    }
    return data | fields


def _zones(rng, number, minutes, flows=(2, 3, 4, 5, 6, 10), covered=0.25):
    names = rng.sample(["a", "b", "c", "d", "e", "f", "g", "h", "lawn", "beds"], number)
    return [
        {"name": name, "first_due": rng.randint(1, 3), "interval": rng.randint(1, 4), "minutes": rng.choice(minutes),
         "flow": rng.choice(flows), "covered": rng.random() < covered}
        for name in names
    ]


def _rain(rng, days, amounts, chance):
    return [rng.choice(amounts) if rng.random() < chance else 0 for _ in range(days)]


def _mixed(rng):
    """A bit of everything."""
    rain = _rain(rng, rng.randint(1, 14), range(1, 10), 0.3)
    return _input(rng, rain, _zones(rng, rng.randint(1, 6), range(5, 40)))


def _wet(rng):
    """Rain at the limit or 1 below it, delays that run into off days and into the next rain."""
    days, limit = rng.randint(5, 16), rng.randint(3, 8)
    rain = _rain(rng, days, [limit, limit, limit - 1, limit + 3, 1], 0.3)
    return _input(rng, rain, _zones(rng, rng.randint(1, 4), [10, 15, 20, 30]), rain_limit=limit,
                  rain_delay=rng.randint(0, 4), off_days=rng.sample(range(1, days + 1), rng.randint(1, days // 3)))


def _full(rng):
    """More zones than fit into a day: equal due days, equal lengths, runs that end exactly at `close`."""
    rain = _rain(rng, rng.randint(1, 8), [1, 2, 9], 0.15)
    zones = _zones(rng, rng.randint(4, 8), [10, 10, 20, 20, 30, 40, 15])
    for zone in zones:
        zone["first_due"], zone["interval"] = rng.randint(1, 2), rng.randint(1, 3)
    return _input(rng, rain, zones, percent=rng.choice([50, 100, 100, 100]), min_run=rng.choice([1, 5]),
                  off_days=[], minutes_per_mm=rng.choice([0, 1, 5]))


def _short(rng):
    """Small rain that shortens runs to about `min_run`, and percentages that don't give whole minutes."""
    rain = _rain(rng, rng.randint(3, 14), [1, 1, 2, 3, 4], 0.6)
    min_run = rng.randint(3, 10)
    zones = _zones(rng, rng.randint(1, 4), range(min_run, min_run + 12), covered=0.15)
    return _input(rng, rain, zones, min_run=min_run, minutes_per_mm=rng.randint(1, 3), rain_limit=rng.choice([4, 5, 50]),
                  percent=rng.choice([85, 90, 95, 100, 105, 110, 133]))


def _extreme(rng):
    """The biggest sizes and numbers the spec allows."""
    days, number = rng.choice([1, 60]), rng.choice([1, 20])
    zones = [
        {"name": "abcdefghijklmnopqrst"[n], "first_due": rng.choice([1, 60]), "interval": rng.choice([1, 7, 60]),
         "minutes": rng.choice([1, 60, 600]), "flow": rng.choice([1, 300, 1000]), "covered": rng.random() < 0.5}
        for n in range(number)
    ]
    opens = rng.choice([0, 1439, 600])
    return _input(rng, _rain(rng, days, [1, 50, 100], 0.2), zones, open=opens, close=rng.choice([opens + 1, 1440]),
                  max_zones=rng.choice([1, 20]), max_flow=1000, percent=rng.choice([1, 100, 200]),
                  minutes_per_mm=rng.choice([0, 20]), min_run=rng.choice([1, 60]), rain_limit=rng.choice([1, 100]),
                  rain_delay=rng.choice([0, 10]))


# Added on 2026-12-29 for the gap in docs/truth-gaps.md. Nothing above uses it.

# (minutes, percent) for which the percentage is a whole number of minutes, and those of them where floats land just above it
_WHOLE = [(minutes, percent) for percent in range(1, 200) if percent != 100
          for minutes in range(1, 601) if minutes * percent % 100 == 0]
_MISSED = [(minutes, percent) for minutes, percent in _WHOLE
           if ceil(minutes * (percent / 100)) > minutes * percent // 100]


def _whole_minutes(rng):
    """Percentages that give whole minutes, so nothing is rounded up. Some runs end at `close` or are a minute too short."""
    pairs = rng.choice([_WHOLE, _MISSED])
    percent = rng.choice(pairs)[1]
    fitting = [minutes for minutes, other in pairs if other == percent]
    zones = _zones(rng, rng.choice([1, 1, 2, 3, 6]), fitting)
    for zone in zones[1:]:
        if rng.random() < 0.3:
            zone["minutes"] = rng.randint(1, 100)
    zones[0]["first_due"] = 1
    run = zones[0]["minutes"] * percent // 100
    rng.shuffle(zones)
    opens = rng.choice([0, 300, 360])
    length = rng.choice([run, run, run + 1, 2 * run, 600, 1000])
    rain = _rain(rng, rng.choice([1, 2, 5, 10]), [1, 2, 3, 9], rng.choice([0, 0.3]))
    min_run = run + 1 if run < 60 and rng.random() < 0.2 else rng.choice([1, 5, 10])
    return _input(rng, rain, zones, percent=percent, open=opens, close=min(1440, opens + length), min_run=min_run)


GAPS = [("whole_minutes", 150, _whole_minutes)]

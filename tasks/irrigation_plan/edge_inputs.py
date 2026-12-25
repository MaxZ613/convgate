"""The edge grader's inputs: the edges spec.md names, written from the spec alone.

Edges:
- a period of one day; one zone
- a day with exactly `rain_limit` rain, and one with 1 mm less
- a rain day that is an off day; an off day within a rain delay; a rain day within the delay of another
- `rain_delay` 0; a delay that reaches the end of the period
- a zone first due on a day without watering, or after the period
- a run time that `percent` makes a whole number of minutes, and one that has to be rounded up
- a run time of exactly `min_run`, and one minute less
- a run time shortened below zero; a covered zone on a day when rain shortens others
- a zone watered on an open day with rain, and due again later
- rain before a zone is first due
- a zone skipped and due again within the period
- a run that ends exactly at `close`, and one that would end a minute later
- a run longer than the whole opening time
- a zone put off with another one after it that still runs, and a zone put off that runs on a later day
- as many zones at once as `max_zones` allows with one more waiting
- running zones that draw exactly `max_flow`, and a zone that must wait for 1 litre
- a zone that starts at the minute another one ends
- a zone that could have started earlier but for the start of the one placed before it
- zones due since the same day with equal run times, and with different ones; zones due since different days
- `open` 0 and `close` 1440
"""
NAMES = ["lawn", "roses", "hedge", "beans", "herbs", "pots", "apples", "ivy", "moss", "fern", "kale", "leeks"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    days = rng.choice([1, 4, 5, 6, 8, 8, 10, 12, 30])
    window = rng.choice([40, 60, 60, 61, 90, 120])
    opens = rng.choice([0, 300, 360, 1440 - window])
    if rng.random() < 0.06:
        opens, window = 0, 1440
    percent = rng.choice([100, 100, 50, 80, 110, 125, 33, 150])
    limit, delay = rng.choice([1, 5, 10, 10]), rng.choice([0, 1, 1, 2, 3])
    rain = [rng.choice([0, 0, 0, 0, 0, 1, 2, 3, limit - 1, limit - 1, limit, limit + 5]) for _ in range(days)]
    if rng.random() < 0.3:
        rain = [min(amount, limit - 1) for amount in rain]
    wet = [day for day, amount in enumerate(rain, 1) if amount >= limit]
    off_days = {rng.randint(1, days) for _ in range(rng.choice([0, 0, 1, 2]))} if days > 1 else set()
    if wet and rng.random() < 0.5:
        off_days.add(min(days, rng.choice(wet) + rng.choice([0, 1, 1, 2])))
    off_days = rng.sample(sorted(off_days), len(off_days))

    flow = rng.choice([1, 20, 21, 30, 100])
    flows = [flow, flow // 2, flow - flow // 2, flow // 2 + 1, flow // 3, 1]
    half = window // 2
    runs = [window, window + 1, half, half, window - half, window - half + 1, window // 3, window // 3]
    runs = rng.sample(runs, 3) + [rng.randint(5, 25)]
    many = 1 if rng.random() < 0.06 else rng.randint(9, 12) if rng.random() < 0.08 else rng.randint(2, 6)
    first = rng.randint(1, 3)
    zones = []
    for name in rng.sample(NAMES, many):
        zones.append({
            "name": name,
            "first_due": rng.choice([first, first, first, 1, 2, rng.choice([*wet, *off_days, 1]), days + 1]),
            "interval": rng.choice([1, 1, 2, 2, 3, 7]),
            "minutes": _minutes(rng, rng.choice(runs), percent),
            "flow": min(flow, max(1, rng.choice(flows))),
            "covered": rng.random() < 0.25,
        })
    if many > 2 and rng.random() < 0.4:  # the second waits for the first, the third fits next to the first at once
        most = flow // 2 + 1
        queue = zip(zones, [most, most, max(1, flow - most)], [half, window // 3, rng.randint(5, 10)])
        for zone, draws, run in queue:
            zone.update(first_due=first, flow=min(flow, draws), minutes=_minutes(rng, run, percent), covered=True)
    per_mm = rng.choice([0, 1, 2, 3, 5, 20])
    min_run = rng.choice([1, 5, 10])
    if rng.random() < 0.7:  # what is left of some zone's run when it is first due, or a minute more
        zone = rng.choice(zones)
        shorter = 0 if zone["covered"] else per_mm * sum(rain[: zone["first_due"]])
        left = _percent(zone["minutes"], percent) - shorter
        min_run = max(1, min(60, left + rng.choice([0, 0, 1])))
    return {
        "rain": rain, "off_days": off_days, "rain_limit": limit, "rain_delay": delay,
        "open": opens, "close": opens + window, "max_zones": rng.choice([1, 2, 2, 2, 3, 20]), "max_flow": flow,
        "percent": percent, "minutes_per_mm": per_mm, "min_run": min_run, "zones": zones,
    }


def _percent(minutes, percent):
    return -(-minutes * percent // 100)


def _minutes(rng, run, percent):
    """Minutes that give this run time at the seasonal setting, or the nearest run time there is."""
    fits = [minutes for minutes in range(1, 601) if _percent(minutes, percent) == run]
    return rng.choice(fits) if fits else max(1, min(600, run * 100 // percent))

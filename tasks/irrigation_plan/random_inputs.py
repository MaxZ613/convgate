"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at the limits, full windows or equal zones, on purpose. Don't tune it to catch more.
"""


def generate(rng):
    """One input. `rng` is a random.Random."""
    days = rng.randint(1, 30)
    opens = rng.randint(0, 600)
    max_flow = rng.randint(20, 100)
    return {
        "rain": [rng.randint(0, 20) if rng.random() < 0.3 else 0 for _ in range(days)],
        "off_days": sorted(rng.sample(range(1, days + 1), rng.randint(0, days // 5))),
        "rain_limit": rng.randint(5, 20),
        "rain_delay": rng.randint(0, 3),
        "open": opens,
        "close": opens + rng.randint(60, 480),
        "max_zones": rng.randint(1, 4),
        "max_flow": max_flow,
        "percent": rng.randint(50, 150),
        "minutes_per_mm": rng.randint(0, 5),
        "min_run": rng.randint(1, 15),
        "zones": [
            {
                "name": "abcdefgh"[number],
                "first_due": rng.randint(1, 7),
                "interval": rng.randint(1, 7),
                "minutes": rng.randint(5, 90),
                "flow": rng.randint(5, max_flow),
                "covered": rng.random() < 0.2,
            }
            for number in range(rng.randint(1, 8))
        ],
    }

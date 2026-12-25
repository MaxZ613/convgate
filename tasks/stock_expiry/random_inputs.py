"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at equal dates, month ends or exact amounts, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta

PRODUCTS = ["bandages", "gloves", "saline", "swabs"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    start = date(2025, 1, 1) + timedelta(rng.randint(0, 700))
    products = rng.sample(PRODUCTS, rng.randint(1, 3))
    return {
        "batches": [_batch(rng, f"b{n + 1}", products, start) for n in range(rng.randint(1, 15))],
        "orders": [
            {
                "product": rng.choice(products),
                "date": str(start + timedelta(rng.randint(0, 60))),
                "units": rng.randint(1, 80),
                "min_days": rng.randint(0, 30),
            }
            for _ in range(rng.randint(0, 20))
        ],
        "count_on": str(start + timedelta(rng.randint(30, 60))),
        "warn_days": rng.randint(0, 60),
    }


def _batch(rng, name, products, start):
    received = start + timedelta(rng.randint(0, 40))
    last = received + timedelta(rng.randint(5, 200))
    kind = rng.random()
    held_from = received + timedelta(rng.randint(0, 40)) if rng.random() < 0.2 else None
    released = held_from is not None and rng.random() < 0.7
    return {
        "id": name,
        "product": rng.choice(products),
        "received": str(received),
        "units": rng.randint(1, 100),
        "expires": None if kind < 0.1 else str(last)[:7] if kind < 0.3 else str(last),
        "held_from": str(held_from) if held_from else None,
        "held_until": str(held_from + timedelta(rng.randint(1, 30))) if released else None,
    }

"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at tier bounds, rounding halves or credit invoices, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    customers = [{"id": f"c{n}", "discount": rng.randint(0, 20) * 100} for n in range(1, rng.randint(1, 5) + 1)]
    bounds = sorted(rng.sample(range(5, 200), rng.randint(0, 3)))
    rates = {"standard": rng.randint(150, 250) * 10, "reduced": rng.randint(50, 100) * 10, "zero": 0}
    return {
        "customers": customers,
        "tiers": [{"up_to": up_to, "discount": n * 250} for n, up_to in enumerate([*bounds, None])],
        "tax_rates": rates,
        "minimum": {"amount": rng.randint(0, 50) * 100, "tax_class": rng.choice(list(rates))},
        "invoices": [
            {
                "id": f"i{n}",
                "customer": rng.choice(customers)["id"],
                "issued": (date(2024, 1, 1) + timedelta(days=rng.randint(0, 60))).isoformat(),
                "lines": [_line(rng, rates) for _ in range(rng.randint(1, 6))],
            }
            for n in range(1, rng.randint(0, 8) + 1)
        ],
    }


def _line(rng, rates):
    quantity = rng.randint(1, 100)
    return {
        "product": f"p{rng.randint(1, 8)}",
        "quantity": -quantity if rng.random() < 0.15 else quantity,
        "unit_price": rng.randint(1, 5000),
        "tax_class": rng.choice(list(rates)),
    }

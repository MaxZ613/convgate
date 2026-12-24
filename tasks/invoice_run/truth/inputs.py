"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import date, timedelta

CLASSES = ["standard", "reduced", "zero", "books", "7a", "a7"]
# Rates that often give an exact half cent on small amounts.
RATES = [0, 500, 1000, 1500, 2000, 2500, 5000, 7500]


def generate(rng):
    """One input. `rng` is a random.Random."""
    kinds = [_small, _small, _small, _volumes, _volumes, _halves, _halves, _minimum, _minimum, _order, _large]
    return rng.choice(kinds)(rng)


def _input(rng, invoices, discounts=RATES[:6], tiers=None, minimum=None, rates=None, customers=None):
    customers = customers or [{"id": f"c{n}", "discount": rng.choice(discounts)} for n in range(rng.randint(1, 3))]
    rng.shuffle(customers)
    rates = rates or {name: rng.choice(RATES) for name in CLASSES[: rng.randint(1, 6)]}
    minimum = rng.choice([0, 0, 1, 50, 1000]) if minimum is None else minimum
    data = {
        "customers": customers,
        "tiers": tiers or _tiers(rng),
        "tax_rates": rates,
        "minimum": {"amount": minimum, "tax_class": rng.choice(list(rates))},
        "invoices": [],
    }
    ids = rng.sample(range(100), len(invoices))
    for number, lines in zip(ids, invoices):
        for line in lines:
            line.setdefault("tax_class", rng.choice(list(rates)))
        data["invoices"].append({"id": f"i{number}", "customer": rng.choice(customers)["id"], "issued": _day(rng),
                                 "lines": lines})
    return data


def _day(rng):
    """Few different days, so that invoices often share one. Both ends of the calendar are among them."""
    if rng.random() < 0.1:
        return rng.choice(["2000-01-01", "2099-12-31", "2024-02-29"])
    return (date(2024, 12, 30) + timedelta(days=rng.randint(0, 3))).isoformat()


def _tiers(rng, bounds=None):
    """The first tier often has a discount too, and the discounts don't always rise."""
    bounds = sorted(rng.sample(range(1, 12), rng.choice([0, 1, 2, 2, 3]))) if bounds is None else bounds
    return [{"up_to": up_to, "discount": rng.choice(RATES[:6])} for up_to in [*bounds, None]]


def _line(rng, quantity, price, products=2):
    return {"product": f"p{rng.randint(1, products)}", "quantity": quantity, "unit_price": price}


def _quantity(rng, credits=0.25, top=8):
    return rng.randint(1, top) * (-1 if rng.random() < credits else 1)


def _small(rng):
    """A bit of everything: small quantities and prices, some credit lines."""
    invoices = [
        [_line(rng, _quantity(rng), rng.randint(0, 60), 3) for _ in range(rng.randint(1, 5))]
        for _ in range(rng.randint(0, 4))
    ]
    return _input(rng, invoices)


def _volumes(rng):
    """The volume of a product is at a tier's bound or one off it, split over lines, often next to a credit line."""
    bounds = sorted(rng.sample(range(2, 40), rng.randint(1, 5)))
    invoices = []
    for _ in range(rng.randint(1, 3)):
        volume = max(1, rng.choice(bounds) + rng.choice([-1, 0, 0, 0, 1]))
        first = rng.randint(1, volume)
        quantities = [first, volume - first] if first < volume else [volume]
        if rng.random() < 0.4:
            quantities.append(-rng.randint(1, 5))
        lines = [{"product": "p1", "quantity": q, "unit_price": rng.randint(1, 300)} for q in quantities]
        if rng.random() < 0.3:
            lines.append({"product": "p2", "quantity": rng.choice(bounds), "unit_price": rng.randint(1, 300)})
        rng.shuffle(lines)
        invoices.append(lines)
    return _input(rng, invoices, tiers=_tiers(rng, bounds), minimum=0)


def _halves(rng):
    """Discounts and taxes that end in exactly half a cent, also for credits, and several lines in one tax class."""
    rates = {name: rng.choice([500, 1000, 2500, 5000]) for name in CLASSES[:2]}
    invoices = []
    for _ in range(rng.randint(1, 3)):
        credits = rng.choice([0, 0.3, 1])
        step = rng.choice([1, 2, 5, 10])
        invoices.append([
            _line(rng, _quantity(rng, credits, 3), rng.randint(1, 20) * step) for _ in range(rng.randint(1, 4))
        ])
    return _input(rng, invoices, discounts=[0, 0, 1000, 2500, 5000], minimum=0, rates=rates)


def _minimum(rng):
    """Subtotals around the minimum, credits that push them below it, and invoices with only credit lines."""
    minimum = rng.choice([1, 10, 100, 100, 205])
    invoices = []
    for _ in range(rng.randint(1, 4)):
        kind = rng.random()
        if kind < 0.3:
            lines = [_line(rng, _quantity(rng, 1, 3), rng.randint(0, 50)) for _ in range(rng.randint(1, 3))]
        elif kind < 0.6:
            lines = [_line(rng, 1, max(0, minimum + rng.choice([-1, 0, 1])))]
        else:
            lines = [_line(rng, 1, minimum + rng.randint(0, 20)), _line(rng, -1, rng.randint(0, minimum + 20))]
        invoices.append(lines)
    plain = rng.random() < 0.5
    tiers = [{"up_to": None, "discount": 0}] if plain else None
    return _input(rng, invoices, discounts=[0] if plain else RATES[:4], tiers=tiers, minimum=minimum)


def _order(rng):
    """Many one-line invoices of a few customers on a few days."""
    invoices = [[_line(rng, _quantity(rng), rng.randint(1, 60))] for _ in range(rng.randint(4, 12))]
    return _input(rng, invoices)


def _large(rng):
    """The biggest sizes the spec allows."""
    customers = [{"id": f"c{n}", "discount": rng.randint(0, 10000)} for n in range(20)]
    bounds = sorted(rng.sample(range(1, 10001), 5))
    rates = {name: rng.randint(0, 10000) for name in CLASSES}
    invoices = [
        [_line(rng, rng.choice([-1, 1, 1]) * rng.randint(1, 10000), rng.randint(0, 1000000), 6)
         for _ in range(rng.randint(1, 12))]
        for _ in range(rng.choice([5, 10, 40]))
    ]
    tiers = [{"up_to": up_to, "discount": rng.randint(0, 10000)} for up_to in [*bounds, None]]
    return _input(rng, invoices, tiers=tiers, minimum=rng.randint(0, 1000000), rates=rates, customers=customers)

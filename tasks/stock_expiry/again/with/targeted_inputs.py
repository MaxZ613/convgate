"""Inputs with equal last days, dates on the edges of the rules, and small amounts that often fit exactly."""
from calendar import monthrange
from datetime import date, timedelta

NAMES = ["a", "a-1", "a1", "a10", "a9", "ab", "b", "9", "10", "-x", "z", "z-9", "z0", "gel", "gel-2", "gel10"]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    # The window of the orders lies around the end of a month, often February or December.
    year = rng.choice([2023, 2024, 2025, 2028, rng.randint(2001, 2095)])
    month = rng.choice([2, 2, 12, rng.randint(1, 12)])
    start = _month_end(date(year, month, 1)) - timedelta(rng.randint(2, 14))
    count_on = start + timedelta(rng.randint(9, 16))
    warn_days = rng.choice([0, 1, 2, 3, 5, 7, 14, 30, 31, rng.randint(0, 1000)])
    large = rng.random() < 0.06
    products = rng.sample(NAMES, rng.randint(4, 6) if large else rng.randint(2, 4))
    batches, orders = [], []
    for product in products:
        _product(rng, product, start, count_on, warn_days, large, batches, orders)
    if rng.random() < 0.3:
        orders.append(_order(rng.choice([n for n in NAMES if n not in products]),
                             start + timedelta(rng.randint(0, 16)), rng.randint(1, 9), 0))
    rng.shuffle(batches)
    rng.shuffle(orders)
    for batch, number in zip(batches, rng.sample(range(1, 121), len(batches))):
        batch["id"] = f"b{number}"
    return {"batches": batches[:100], "orders": orders[:100], "count_on": str(count_on), "warn_days": warn_days}


def _product(rng, product, start, count_on, warn_days, large, batches, orders):
    span = (count_on - start).days
    days = sorted(start + timedelta(rng.randint(1, span - 1)) for _ in range(rng.randint(2, 5)))
    if rng.random() < 0.5:
        days[rng.randrange(len(days))] = rng.choice(days)
    scale = rng.choice([1, 1, 1, 1, 7, 500])

    edges = [count_on - timedelta(1), count_on, count_on + timedelta(warn_days), count_on + timedelta(warn_days - 1)]
    lasts = [
        rng.choice(edges),
        _month_end(rng.choice([start, count_on])),
        rng.choice([_month_end(count_on + timedelta(warn_days)), count_on + timedelta(rng.randint(1, 40))]),
        rng.choice([rng.choice(days), rng.choice(edges), None]),
    ]
    lasts = rng.sample(lasts, rng.randint(2, 3))

    for _ in range(rng.randint(10, 16) if large else rng.randint(3, 6)):
        received = start - timedelta(rng.randint(0, 20))
        if rng.random() < 0.3:
            received = rng.choice([*days, count_on]) - timedelta(rng.randint(0, 1))
        held_from = held_until = None
        if rng.random() < 0.3:
            held_from = rng.choice([*days, count_on]) - timedelta(rng.choice([0, 0, 1, 3]))
            if rng.random() < 0.75:
                later = [day for day in [*days, count_on] if day > held_from]
                held_until = rng.choice(later) if later and rng.random() < 0.8 else held_from + timedelta(rng.randint(1, 9))
        batches.append({
            "id": "",
            "product": product,
            "received": str(received),
            "units": scale * rng.randint(2, 9),
            "expires": _printed(rng, rng.choice(lasts)),
            "held_from": held_from and str(held_from),
            "held_until": held_until and str(held_until),
        })

    days += [count_on + timedelta(rng.choice([0, 0, 1, 6])) for _ in range(rng.randint(0, 1))]
    days += [rng.choice(days) for _ in range(rng.randint(10, 14) if large else 0)]
    for day in days:
        units = scale * rng.choice([1, 2, 2, 3, 3, 4, 5, 6, 8, 11])
        if rng.random() < 0.15:
            units += rng.randint(0, 1)
        ends = [last for last in lasts if last and 0 <= (last - day).days < 1000]
        min_days = 0
        if ends and rng.random() < 0.55:
            min_days = (rng.choice(ends) - day).days + (rng.random() < 0.25)
        orders.append(_order(product, day, units, min_days))


def _order(product, day, units, min_days):
    return {"product": product, "date": str(day), "units": units, "min_days": min_days}


def _month_end(day):
    return day.replace(day=monthrange(day.year, day.month)[1])


def _printed(rng, last):
    if last is None:
        return None
    return str(last)[:7] if last == _month_end(last) and rng.random() < 0.6 else str(last)

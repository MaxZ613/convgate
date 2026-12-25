"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import date, timedelta

FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _ties, _ties, _ties, _months, _months, _holds, _holds, _count, _extreme])(rng)


def _text(day):
    return str(min(LAST, max(FIRST, day)))


def _batch(product, received, units, expires, held_from=None, held_until=None):
    """`expires` is a day, a month as text, or None."""
    if isinstance(expires, date):
        expires = _text(expires)
    if held_from is not None:
        held_from = min(held_from, LAST - timedelta(1))
        held_until = held_until and _text(max(held_until, held_from + timedelta(1)))
        held_from = _text(held_from)
    return {"product": product, "received": _text(received), "units": units, "expires": expires,
            "held_from": held_from, "held_until": held_until}


def _order(product, day, units, min_days=0):
    return {"product": product, "date": _text(day), "units": units, "min_days": min_days}


def _input(rng, batches, orders, count_on, warn_days):
    rng.shuffle(batches)
    rng.shuffle(orders)
    names = ["a", "b", "c", "a-1", "a-2", "b10", "b9", "x", "y", "z"] + [f"n{i}" for i in range(90)]
    names = rng.sample(names, len(batches))
    batches = [{"id": name} | batch for name, batch in zip(names, batches)]
    return {"batches": batches, "orders": orders, "count_on": _text(count_on), "warn_days": warn_days}


def _start(rng):
    return date(rng.choice([2023, 2024, 2025, 2028]), rng.randint(1, 12), rng.randint(1, 28))


def _mixed(rng):
    """A bit of everything within a few days."""
    start = _start(rng)

    def day(last=8):
        return start + timedelta(rng.randint(0, last))

    batches = []
    for _ in range(rng.randint(0, 7)):
        held = day() if rng.random() < 0.3 else None
        until = held + timedelta(rng.randint(1, 4)) if held and rng.random() < 0.7 else None
        expires = rng.choice([None, day(12), day(12), day(12), day(12), _text(day())[:7]])
        batches.append(_batch(rng.choice("ppq"), day(5), rng.randint(1, 8), expires, held, until))
    orders = [_order(rng.choice("pppqr"), day(9), rng.randint(1, 9), rng.choice([0, 0, 1, 2, 4]))
              for _ in range(rng.randint(0, 9))]
    return _input(rng, batches, orders, start + timedelta(rng.randint(5, 10)), rng.randint(0, 6))


def _ties(rng):
    """Batches with the same last day or none, and orders around the size of one batch or of all."""
    start = _start(rng)
    lasts = [None, start + timedelta(8), start + timedelta(9)]
    batches = [_batch("p", start, rng.randint(1, 6), rng.choice(lasts)) for _ in range(rng.randint(2, 6))]
    total = sum(batch["units"] for batch in batches)
    orders = []
    for _ in range(rng.randint(2, 7)):
        units = rng.choice([rng.randint(1, 3), rng.randint(1, 3), rng.randint(3, 9),
                            max(1, total + rng.randint(-2, 1))])
        orders.append(_order("p", start + timedelta(rng.randint(1, 3)), units))
    return _input(rng, batches, orders, start + timedelta(rng.choice([2, 4, 9, 10])), rng.randint(0, 3))


def _months(rng):
    """Months without a day next to days at the end of the same month."""
    year, month = rng.choice([2023, 2024, 2100 - 1, 2000]), rng.choice([1, 2, 2, 4, 11, 12])
    end = (date(year, month, 28) + timedelta(4)).replace(day=1) - timedelta(1) if month < 12 else date(year, 12, 31)
    batches = []
    for _ in range(rng.randint(1, 5)):
        expires = rng.choice([_text(end)[:7], _text(end)[:7], end, end - timedelta(1), end + timedelta(1)])
        batches.append(_batch("p", end - timedelta(rng.randint(3, 50)), rng.randint(1, 6), expires))
    orders = [_order("p", end + timedelta(rng.randint(-4, 1)), rng.randint(1, 7), rng.randint(0, 2))
              for _ in range(rng.randint(0, 5))]
    return _input(rng, batches, orders, end + timedelta(rng.randint(-5, 1)), rng.randint(0, 6))


def _holds(rng):
    """Orders on the first and last days of a hold, and a count during it."""
    start = _start(rng)
    batches, days = [], []
    for _ in range(rng.randint(1, 4)):
        held = start + timedelta(rng.randint(1, 5))
        until = held + timedelta(rng.randint(1, 4)) if rng.random() < 0.75 else None
        days += [held - timedelta(1), held, held + timedelta(5)] + ([until - timedelta(1), until] if until else [])
        batches.append(_batch("p", start, rng.randint(2, 9), start + timedelta(rng.randint(6, 30)), held, until))
    if rng.random() < 0.5:
        batches.append(_batch("p", start, rng.randint(1, 5), None))
    orders = [_order("p", rng.choice(days), rng.randint(1, 5)) for _ in range(rng.randint(1, 6))]
    return _input(rng, batches, orders, rng.choice(days) + timedelta(rng.randint(0, 3)), rng.randint(0, 20))


def _count(rng):
    """Arrivals, orders and last days right around the count."""
    count_on = _start(rng)
    warn = rng.randint(0, 4)

    def near(*offsets):
        return count_on + timedelta(rng.choice(offsets))

    batches = [_batch(rng.choice("pq"), near(-3, -2, -1, 0, 1), rng.randint(1, 9),
                      near(-1, 0, 1, warn - 1, warn, warn + 1))
               for _ in range(rng.randint(1, 6))]
    orders = [_order(rng.choice("pq"), near(-2, -1, -1, 0, 1), rng.randint(1, 6), rng.randint(0, 2))
              for _ in range(rng.randint(0, 5))]
    return _input(rng, batches, orders, count_on, warn)


def _extreme(rng):
    """The biggest sizes, the first and last dates the spec allows, and sometimes nothing at all."""
    start = rng.choice([FIRST, date(2050, 1, 1), LAST - timedelta(60)])
    batches = []
    for _ in range(rng.choice([0, 1, 20, 100])):
        month = rng.choice(["2099-12", "2000-02", "2050-02"])
        expires = rng.choice([None, start + timedelta(rng.randint(0, 1100)), month])
        received = start + timedelta(rng.randint(0, 30))
        batches.append(_batch(rng.choice("pqrs"), received, rng.randint(1, 10_000), expires))
    orders = [_order(rng.choice("pqrs"), start + timedelta(rng.randint(0, 60)), rng.choice([1, 500, 10_000]),
                     rng.choice([0, 30, 1000])) for _ in range(rng.choice([0, 1, 30, 100]))]
    return _input(rng, batches, orders, start + timedelta(rng.randint(0, 60)), rng.choice([0, 30, 1000]))

"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- received-day: an order on the day on which a batch of its product arrives
- received-next: an order that uses a batch on the day after it arrived
- received-count: a batch that arrives on the day of the count
- received-before-count: a batch that arrives the day before the count
- last-day: an order that uses a batch on its last day
- days-equal: an order that uses a batch whose last day is exactly `min_days` (1 or more) days away
- days-short: a batch whose last day is one day too early for an order
- month-used: an order that uses a batch with only a month printed on it
- month-february: a batch that expires in a February, printed as a month
- month-same: a batch with a month and one with a day that have the same last day, both open to an order
- hold-first: an order on the first day of a hold
- hold-before: an order that uses a batch the day before its hold
- hold-release: an order that uses a batch on the day on which it is released
- hold-last: an order on the last day of a hold
- hold-open: an order after the start of a hold without an end
- hold-count: units on hold on the day of the count
- never-last: an order open to batches that expire and batches that don't
- never-days: an order with `min_days` of 1 or more that uses a batch that doesn't expire
- tie-units: batches with the same last day and different numbers of units left
- tie-left: such a tie in which earlier orders changed which batch has the fewest
- tie-listed: batches with the same last day and the same number of units left
- tie-never: several batches that don't expire
- single-exact: a batch with exactly the units of the order
- single-later: the first batch is too small, but a later one has enough
- split: an order taken from several batches
- split-all: an order for exactly the units of several batches together
- over-by-one: an order for one unit more than there is
- down-then-served: an order that is turned down, and a later one for the same product that is not
- used-up: a batch with nothing left when a later order comes
- same-date: several orders for one product on one day
- unsorted: orders that are not listed by date
- order-before-count: an order on the day before the count
- order-on-count: an order on the day of the count
- unknown: an order for a product without batches
- expired-yesterday: units whose last day is the day before the count
- expires-on-count: units whose last day is the day of the count
- warn-last: units whose last day is the last one of the warning period
- warn-after: units whose last day is the day after the warning period
- warn-zero: `warn_days` is 0
- not-arrived: a product of which nothing has arrived at the count
- code-order: products whose order depends on `-`, digits and letters
- no-batches: `batches` is empty
- no-orders: `orders` is empty
- large: 30 or more batches
"""
from datetime import date, timedelta

STARTS = [
    date(2024, 2, 20), date(2025, 2, 18), date(2025, 12, 20), date(2025, 4, 21), date(2028, 2, 20),
    date(2025, 7, 24),
]
PRODUCTS = ["gel", "gel-2", "gel2", "a", "9mm", "tape"]
UNITS = [1, 5, 5, 10, 10, 10, 20, 30]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    start = rng.choice(STARTS)
    products = rng.sample(PRODUCTS, rng.choice([1, 1, 2, 3]))
    count_on = start + timedelta(rng.randint(5, 13))
    warn_days = rng.choice([0, 1, 2, 7, 30, 1000])
    large = rng.random() < 0.07
    orders = [] if rng.random() < 0.03 else [
        _order(rng, products, start, count_on) for _ in range(rng.randint(20, 60) if large else rng.randint(2, 8))
    ]
    limits = [count_on + timedelta(days) for days in (-1, 0, warn_days - 1, warn_days)]
    batches = []
    for number in range(0 if rng.random() < 0.05 else rng.randint(30, 60) if large else rng.randint(2, 8)):
        batches.append(_batch(rng, f"b-{number}", products, start, count_on, orders, limits, batches))
    rng.shuffle(batches)
    for order in orders:
        if rng.random() < 0.3:  # as much as some batches of the product hold together, or one more
            units = [batch["units"] for batch in batches if batch["product"] == order["product"]]
            order["units"] = max(1, sum(units[: rng.randint(1, 3)])) + rng.choice([0, 0, 1])
    if orders and rng.random() < 0.1:
        rng.choice(orders)["product"] = rng.choice(["unknown", "gel-"])
    return {"batches": batches, "orders": orders, "count_on": str(count_on), "warn_days": warn_days}


def _order(rng, products, start, count_on):
    if rng.random() < 0.75:
        day = start + timedelta(rng.randint(0, 9))
    else:
        day = count_on - timedelta(rng.choice([0, 1, 1, -1]))
    return {
        "product": rng.choice(products),
        "date": str(day),
        "units": rng.choice([1, 5, 5, 10, 15, 20, 25]),
        "min_days": rng.choice([0, 0, 0, 1, 2, 7, 30, 1000]),
    }


def _batch(rng, name, products, start, count_on, orders, limits, batches):
    """A batch that arrives, expires and is on hold close to the days on which that matters."""
    order = rng.choice(orders) if orders else {"product": products[0], "date": str(start), "min_days": 0}
    product = order["product"] if rng.random() < 0.7 else rng.choice(products)
    day = date.fromisoformat(order["date"])
    kind = rng.random()
    if kind < 0.65:
        received = start - timedelta(rng.randint(1, 30))
    elif kind < 0.85:
        received = day - timedelta(rng.choice([0, 1, 1]))
    else:
        received = count_on - timedelta(rng.choice([0, 1, -1]))
    held_from, held_until = _hold(rng, day)
    return {
        "id": name,
        "product": product,
        "received": str(received),
        "units": rng.choice(UNITS),
        "expires": _expires(rng, order, day, limits, batches),
        "held_from": held_from and str(held_from),
        "held_until": held_until and str(held_until),
    }


def _expires(rng, order, day, limits, batches):
    kind = rng.random()
    if kind < 0.15:
        return None
    if kind < 0.35 and batches:  # the same as another batch
        return rng.choice(batches)["expires"]
    if kind < 0.6:
        last = rng.choice(limits)
    elif kind < 0.85:
        last = day + timedelta(order["min_days"] - rng.choice([0, 0, 1]))
    else:
        last = day + timedelta(rng.randint(5, 90))
    if rng.random() < 0.3:  # the month, or its final day in full
        final = (last.replace(day=1) + timedelta(31)).replace(day=1) - timedelta(1)
        return rng.choice([str(final)[:7], str(final)[:7], str(final)])
    return str(last)


def _hold(rng, day):
    """A hold that starts on, before or after `day`, or is released then."""
    if rng.random() < 0.65:
        return None, None
    if rng.random() < 0.5:
        held_from = day + timedelta(rng.choice([0, 0, 1, -3]))
        return held_from, rng.choice([None, held_from + timedelta(1), held_from + timedelta(20)])
    held_until = day + timedelta(rng.choice([0, 0, 1]))
    return held_until - timedelta(rng.randint(1, 10)), held_until

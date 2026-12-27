"""Targeted inputs: few products, few different days and amounts, so that equal days, month ends and exact amounts are common."""
from calendar import monthrange
from datetime import date, timedelta

PRODUCTS = ["a-2", "a10", "a2", "ab", "b", "b-", "0c"]
AMOUNTS = [2, 5, 5, 8, 10, 10, 15, 20, 20, 30, 40]


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.05
    year = rng.choice([2000, 2023, 2024, 2025, 2028, 2096]) if rng.random() < 0.6 else rng.randint(2001, 2097)
    month = rng.choice([2, 2, 12, rng.randint(1, 12)])
    turn = date(year, month, monthrange(year, month)[1])  # a final day of a month, inside the days of the orders
    start = turn - timedelta(rng.randint(2, 9))
    days = rng.randint(30, 45) if large else rng.randint(9, 16)
    count_on = start + timedelta(days - rng.randint(0, 3))
    products = rng.sample(PRODUCTS, rng.randint(3, 6) if large else rng.randint(1, 3))
    names = [f"{letter}{n}" for letter in "xk" for n in range(1, 61)]
    names = rng.sample(names, 100) if large else rng.sample(names[:12] + names[60:72], 24)

    batches = []
    for product in products:
        lasts = [_last(rng, start, days, turn, count_on) for _ in range(rng.randint(6, 9) if large else rng.randint(2, 4))]
        for _ in range(rng.randint(10, 16) if large else rng.randint(3, 6)):
            batches.append(_batch(rng, names.pop(), product, rng.choice(lasts), start, days, count_on))
    rng.shuffle(batches)

    orders = [_order(rng, batches, products, start, days, count_on)
              for _ in range(rng.randint(60, 100) if large else rng.randint(7, 7 + 4 * len(products)))]
    ends = [_day(batch["expires"]) for batch in batches if batch["expires"]]
    ahead = [(end - count_on).days + rng.choice([0, 1, 1]) for end in ends if end >= count_on]
    return {
        "batches": batches if rng.random() < 0.99 else [],
        "orders": orders if rng.random() < 0.99 else [],
        "count_on": str(count_on),
        "warn_days": rng.choice(ahead) if ahead and rng.random() < 0.8 else rng.choice([0, 1, 7, 30]),
    }


def _last(rng, start, days, turn, count_on):
    """What is printed on a batch."""
    kind = rng.random()
    if kind < 0.12:
        return None
    if kind < 0.27:
        return str(turn)[:7]
    if kind < 0.35:
        return str(turn)
    if kind < 0.47:
        return str(turn + timedelta(rng.randint(1, 100)))[:7]
    if kind < 0.65:
        return str(count_on + timedelta(rng.choice([-1, 0, 1, 3])))
    if kind < 0.9:
        return str(start + timedelta(rng.randint(3, days + 12)))
    return str(start + timedelta(rng.randint(60, 700)))


def _batch(rng, name, product, expires, start, days, count_on):
    received = start + timedelta(rng.randint(-4, 3) if rng.random() < 0.7 else rng.randint(0, days))
    if rng.random() < 0.06:
        received = count_on - timedelta(rng.randint(0, 1))
    held_from = held_until = None
    if rng.random() < 0.28:
        held_from = start + timedelta(rng.randint(0, days - 2))
        if rng.random() < 0.75:
            held_until = held_from + timedelta(rng.randint(1, 6))
    return {
        "id": name,
        "product": product,
        "received": str(received),
        "units": rng.choice(AMOUNTS),
        "expires": expires,
        "held_from": held_from and str(held_from),
        "held_until": held_until and str(held_until),
    }


def _order(rng, batches, products, start, days, count_on):
    product = rng.choice(products)
    own = [batch for batch in batches if batch["product"] == product]
    aim = rng.choice(own)
    on = start + timedelta(rng.randint(0, days))
    kind = rng.random()
    if kind < 0.12:
        on = _day(aim["received"]) + timedelta(rng.randint(0, 1))
    elif kind < 0.24 and aim["held_from"]:
        on = _day(aim["held_until"] or aim["held_from"]) - timedelta(rng.randint(0, 1))
    elif kind < 0.3:
        on = count_on - timedelta(rng.randint(0, 1))
    min_days = rng.choice([0, 0, 1, 3])
    if aim["expires"] and rng.random() < 0.45:
        min_days = min(1000, max(0, (_day(aim["expires"]) - on).days + rng.choice([0, 0, 0, 1])))
    units = rng.choice([1, 2, 3, 5, 5, 7, 10, 10, 15])
    if rng.random() < 0.25:
        units = sum(batch["units"] for batch in rng.sample(own, min(len(own), 2)))
    return {"product": product, "date": str(on), "units": units, "min_days": min_days}


def _day(text):
    if len(text) == 7:
        text += f"-{monthrange(int(text[:4]), int(text[5:]))[1]}"
    return date.fromisoformat(text)

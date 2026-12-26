"""Inputs in which dates, units and last days often meet exactly."""
from calendar import monthrange
from datetime import date, timedelta

NAMES = ["a", "a-", "a-b", "a1", "a10", "a9", "ab", "b", "-a", "0a", "9", "10", "z-1", "z1", "zz"]
SPECIAL = [date(2024, 2, 26), date(2028, 2, 25), date(2025, 2, 24), date(2027, 12, 27), date(2000, 2, 25),
           date(2096, 2, 24), date(2025, 4, 26), date(2026, 7, 28)]


def month_end(day, later=0):
    """The final day of the month that is `later` months after the month of `day`."""
    months = day.year * 12 + day.month - 1 + later
    year, month = months // 12, months % 12 + 1
    return date(year, month, monthrange(year, month)[1])


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    start = rng.choice(SPECIAL) if rng.random() < 0.6 else date(2001, 1, 1) + timedelta(rng.randint(0, 34000))
    large = rng.random() < 0.06
    span = rng.choice([5, 8, 12]) if not large else 30
    days = [start + timedelta(n) for n in range(span + 1)]
    count_on = days[-1] - timedelta(rng.choice([0, 0, 1, 2]))
    products = rng.sample(NAMES, rng.choice([1, 2, 2, 3]) if not large else 5)

    # A few last days that many batches share: around the days of the orders, around the count, and at the ends of months.
    lasts = [rng.choice(days[2:]), rng.choice(days[2:]), count_on + timedelta(rng.randint(-1, 1)),
             month_end(start), month_end(start, rng.randint(1, 3)), month_end(start, rng.randint(1, 14)),
             count_on + timedelta(rng.randint(2, 70))]
    lasts = rng.sample(lasts, rng.randint(3, 5))
    top = rng.choice([4, 9, 9, 15])

    names = rng.sample(range(1, 200), 100)
    batches = []
    for n in range(rng.randint(5, 13) if not large else rng.randint(35, 70)):
        early = days[0] - timedelta(rng.randint(1, 20))
        received = rng.choice([early, early, early, rng.choice(days[:-1]), rng.choice(days)])
        batches.append({
            "id": f"{rng.choice(['b', 'b', 'lot-', ''])}{names[n]}", "product": rng.choice(products),
            "received": str(received), "units": rng.randint(1, top),
            "expires": _expires(rng, rng.choice(lasts)), **_hold(rng, days),
        })
    orders = []
    for _ in range(rng.randint(7, 16) if not large else rng.randint(40, 80)):
        day = rng.choice(days if rng.random() < 0.4 else days[:-2])
        gap = (rng.choice(lasts) - day).days + rng.choice([-1, 0, 0, 0, 1])
        orders.append({
            "product": rng.choice(products) if rng.random() < 0.97 else "none-such", "date": str(day),
            "units": rng.randint(1, top * rng.choice([1, 1, 2]) // 2 + 1),
            "min_days": gap if 0 <= gap <= 1000 and rng.random() < 0.5 else rng.choice([0, 0, 0, 1, 2]),
        })
    if rng.random() < 0.08:
        factor = rng.randint(2, 300)
        for item in batches + orders:
            item["units"] *= factor
    gap = (rng.choice(lasts) - count_on).days + rng.choice([0, 1])
    warn_days = gap if gap >= 0 and rng.random() < 0.8 else rng.choice([0, 1, 7, 30, 1000])
    return {"batches": batches, "orders": orders, "count_on": str(count_on), "warn_days": warn_days}


def _expires(rng, last):
    if rng.random() < 0.12:
        return None
    return str(last)[:7] if last == month_end(last) and rng.random() < 0.5 else str(last)


def _hold(rng, days):
    if rng.random() < 0.7:
        return {"held_from": None, "held_until": None}
    first = rng.randrange(len(days))
    until = days[first] + timedelta(rng.choice([1, 1, 2, 3, 5]))
    return {"held_from": str(days[first]), "held_until": str(until) if rng.random() < 0.7 else None}

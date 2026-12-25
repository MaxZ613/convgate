"""A few products with many batches and orders in the same few weeks, with last days, holds and limits that touch."""
from calendar import monthrange
from datetime import date, timedelta


def generate(rng):
    first = date(rng.randint(2000, 2098), rng.randint(1, 12), rng.randint(8, 28))
    if rng.random() < 0.3:
        first = date(rng.choice([2024, 2023, 2028, 2096]), rng.choice([2, 12]), rng.randint(8, 20))

    def day(n):
        return (first + timedelta(days=n)).isoformat()

    count = rng.choice([8, 12, 15, 18])  # the day of the count, as the days after `first`
    month_end = monthrange(first.year, first.month)[1] - first.day
    following = first + timedelta(days=month_end + 1)
    next_end = month_end + monthrange(following.year, following.month)[1]
    ends = [month_end, next_end, count, count - 1, count + 1, rng.randint(2, 30), rng.randint(2, 30)]
    ends = rng.sample(ends, rng.choice([2, 3, 4]))  # few, so that many batches share their last day
    warn = max(0, rng.choice([end - count + rng.choice([0, 0, 1]) for end in ends] + [0, 1, 30]))

    products = rng.sample(["gauze", "tape", "tape-2", "a", "0", "zinc"], rng.choice([1, 2, 3, 3]))
    most = rng.choice([4, 12, 30])
    order_days = sorted(rng.sample(range(1, count + 3), rng.randint(4, min(8, count + 1))))
    batches, orders = [], []
    for product in products:
        for _ in range(rng.randint(3, 7)):
            received = rng.choice([-1, 0, 0, 0, rng.choice(order_days), rng.randint(-3, count + 1), count - 1])
            end = rng.choice([*ends, *ends, None])
            if end is None:
                expires = None
            elif end in (month_end, next_end) and rng.random() < 0.6:
                expires = day(end)[:7]
            else:
                expires = day(end)
            held_from = held_until = None
            if rng.random() < 0.5:
                one = rng.choice([*order_days[:-1], rng.randint(0, count)])
                later = [n for n in order_days if n > one] or [one + 1]
                two = rng.choice([*later, *later[:2], *later[:2], count, count + 1, one + 1, 0])
                held_from = day(one)
                held_until = day(two) if two > one else None
            batches.append({"product": product, "received": day(received), "units": rng.randint(1, most),
                            "expires": expires, "held_from": held_from, "held_until": held_until})
        for _ in range(rng.randint(5, 10)):
            when = rng.choice(order_days)
            keep = rng.choice([0, 0, 0, max(0, rng.choice(ends) - when + rng.choice([0, 0, 0, 1, -1])), rng.randint(0, 20)])
            units = rng.choice([rng.randint(1, most), rng.randint(1, most), rng.randint(1, max(1, most // 2)),
                                rng.randint(1, 3 * most)])
            orders.append({"product": product, "date": day(when), "units": units, "min_days": keep})
    if rng.random() < 0.2:
        orders.append({"product": "none", "date": day(order_days[0]), "units": 1, "min_days": 0})
    rng.shuffle(batches)
    names = rng.sample(range(100), len(batches))
    batches = [{"id": f"b-{name}", **batch} for name, batch in zip(names, batches)]
    rng.shuffle(orders)
    return {"batches": batches, "orders": orders, "count_on": day(count), "warn_days": warn}

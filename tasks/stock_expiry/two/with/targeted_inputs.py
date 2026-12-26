"""Inputs in which each product is a small scene around the days and amounts where a rule of the spec changes its answer."""
from calendar import monthrange
from datetime import date, timedelta

NAMES = ["a", "a-1", "a1", "ab", "b", "b-2", "10", "9", "-z", "z", "gel", "gel-xl", "gel2", "tape", "0", "tap"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    kind = rng.random()
    if kind < 0.02:
        return {"batches": [], "orders": [_order("a", date(2025, 3, 1), 1, 0)][: rng.randint(0, 1)],
                "count_on": str(date(2025, 3, rng.randint(1, 9))), "warn_days": rng.randint(0, 3)}
    world = World(rng)
    if kind < 0.08:
        scenes = [_large]
    else:
        scenes = [_ties, _stock, _hold, _month, *rng.sample([_split, _keeps, _arrival, _rivals, _count_day, _single], 3)]
        scenes = rng.sample(scenes, rng.randint(5, 7)) + [_mixed]
    for name, scene in zip(rng.sample(NAMES, len(scenes)), scenes):
        world.product = name
        scene(rng, world)
    if rng.random() < 0.3:
        world.product = "none"
        world.order(world.count - timedelta(1), 1, 0)
    rng.shuffle(world.batches)
    rng.shuffle(world.orders)
    ids = rng.sample(range(1, 150), len(world.batches))
    for number, batch in zip(ids, world.batches):
        batch["id"] = f"{rng.choice('bkx')}{number}"
    return {"batches": world.batches[:100], "orders": world.orders[:100],
            "count_on": str(world.count), "warn_days": world.warn}


class World:
    def __init__(self, rng):
        year = rng.choice([2023, 2024, 2025, 2027, 2028, rng.randint(2002, 2094)])
        month = rng.choice([1, 2, 2, 3, 12, 12, rng.randint(1, 12)])
        self.rng, self.batches, self.orders, self.product = rng, [], [], None
        self.count = date(year, month, 1) + timedelta(rng.randint(0, 40))
        self.warn = rng.choice([0, 1, 2, 3, 5, 7, 10, 30, rng.randint(0, 60), rng.randint(0, 1000)])

    def before(self, days):
        return self.count - timedelta(days)

    def batch(self, received, units, last, hold=(None, None)):
        self.batches.append({
            "id": "", "product": self.product, "received": str(received), "units": units,
            "expires": None if last is None else str(last),
            "held_from": hold[0] and str(hold[0]), "held_until": hold[1] and str(hold[1])})

    def order(self, day, units, min_days):
        self.orders.append(_order(self.product, day, units, max(0, min(1000, min_days))))


def _order(product, day, units, min_days):
    return {"product": product, "date": str(day), "units": units, "min_days": min_days}


def _month_of(day):
    return str(day)[:7]


def _final(day):
    return day.replace(day=monthrange(day.year, day.month)[1])


def _ties(rng, w):
    """Batches with one last day, the units of one falling below those of another."""
    last = _final(w.count) if rng.random() < 0.5 else w.count + timedelta(rng.randint(0, 40))
    texts = [last, _month_of(last)] if last == _final(last) else [last]
    if rng.random() < 0.25:
        texts = [None]
    left, gone = rng.randint(4, 9), rng.randint(4, 9)
    w.batch(w.before(12), left + gone, rng.choice(texts))
    w.batch(w.before(7), left + rng.choice([0, 1, rng.randint(1, gone - 1)]), rng.choice(texts))
    if rng.random() < 0.5:
        w.batch(w.before(7), left + gone + rng.randint(0, 3), rng.choice(texts))
    w.order(w.before(rng.randint(8, 11)), gone, 0)
    w.order(w.before(rng.randint(4, 6)), rng.randint(1, left), 0)
    if rng.random() < 0.5:
        w.order(w.before(rng.randint(1, 3)), 2 * left + rng.randint(0, 2), 0)


def _stock(rng, w):
    """Last days around the count and around the end of the warning period."""
    days = [w.before(1), w.count, w.count + timedelta(w.warn), w.count + timedelta(max(0, w.warn - 1)),
            _month_of(w.count), _month_of(w.count.replace(day=1) - timedelta(1)), None]
    units = rng.sample(range(1, 40), 9)
    for last in rng.sample(days, rng.randint(4, 6)):
        start = w.before(rng.randint(0, 9))
        hold = rng.choice([(None, None), (None, None), (start, None), (w.before(3), w.count), (w.count, None),
                           (w.before(3), w.count + timedelta(1))])
        w.batch(w.before(rng.randint(1, 20)), units.pop(), last, hold)
    if rng.random() < 0.6:
        w.batch(w.count + timedelta(rng.randint(0, 1)), units.pop(), rng.choice(days))


def _hold(rng, w):
    """Orders on the days around the first day of a hold and the day of release."""
    length = rng.randint(1, 5)
    until = w.before(rng.randint(1, 4))
    start = until - timedelta(length)
    open_end = rng.random() < 0.25
    w.batch(start - timedelta(rng.randint(1, 5)), 30, w.count + timedelta(rng.randint(0, 9)),
            (start, None if open_end else until))
    if rng.random() < 0.6:
        w.batch(start - timedelta(6), rng.randint(20, 40), None)
    for day in {start - timedelta(1), start, until - timedelta(1), until}:
        if rng.random() < 0.85:
            w.order(day, rng.randint(1, 6), 0)


def _month(rng, w):
    """A month without a day, next to days at the end of that month and the start of the next."""
    day = w.before(rng.randint(1, 12))
    final = _final(day)
    w.batch(w.before(50), rng.randint(5, 15), _month_of(day))
    for last in rng.sample([final, final - timedelta(1), final + timedelta(1), day], 2):
        w.batch(w.before(50), rng.randint(5, 15), last)
    w.order(day, rng.randint(1, 5), (final - day).days)
    w.order(day, rng.randint(1, 12), rng.choice([0, (final - day).days + 1]))
    if final < w.count:
        w.order(final, rng.randint(1, 5), 0)


def _split(rng, w):
    """Several batches that only together have enough, and orders for all there is or one more."""
    units = [rng.randint(1, 9) for _ in range(rng.randint(2, 4))]
    lasts = [w.count + timedelta(rng.randint(-1, 6)) for _ in units]
    if rng.random() < 0.5:
        lasts[0] = None
    for amount, last in zip(units, lasts):
        w.batch(w.before(rng.randint(6, 12)), amount, last)
    total = sum(units)
    w.order(w.before(5), total + 1, 0)
    first = rng.choice([0, rng.randint(1, total - 1)])
    if first:
        w.order(w.before(4), first, 0)
    w.order(w.before(rng.randint(2, 3)), total - first, 0)
    w.order(w.before(1), 1, 0)


def _single(rng, w):
    """A small batch first in the sequence, and later ones that have enough for the whole order."""
    small = rng.randint(1, 6)
    need = small + rng.randint(1, 5)
    first = w.count + timedelta(rng.randint(0, 5))
    w.batch(w.before(9), small, first)
    w.batch(w.before(9), need + rng.choice([0, 0, 1, 9]), first + timedelta(rng.randint(0, 3)))
    w.batch(w.before(9), need + rng.randint(0, 3), rng.choice([None, first + timedelta(rng.randint(2, 9))]))
    w.order(w.before(5), need, 0)
    w.order(w.before(rng.randint(1, 5)), rng.choice([small, need]), 0)


def _keeps(rng, w):
    """Goods that keep exactly as long as asked, or a day less."""
    day, far = w.before(rng.randint(1, 8)), rng.choice([1, 10, 60, 365, 1000])
    keep = rng.choice([0, 1, rng.randint(0, far), far])
    last = day + timedelta(keep)
    w.batch(day - timedelta(4), rng.randint(5, 12), last)
    if keep:
        w.batch(day - timedelta(4), rng.randint(5, 12), last - timedelta(1))
    if rng.random() < 0.5:
        w.batch(day - timedelta(4), rng.randint(5, 12), None)
    w.order(day, rng.randint(1, 5), keep)
    w.order(day, rng.randint(1, 5), keep + 1)


def _arrival(rng, w):
    """Orders on the day a batch arrives and on the next."""
    day = w.before(rng.randint(2, 9))
    w.batch(day, rng.randint(8, 15), w.count + timedelta(rng.randint(0, 9)))
    if rng.random() < 0.5:
        w.batch(day - timedelta(3), rng.randint(8, 15), w.count + timedelta(rng.randint(5, 20)))
    w.order(day, rng.randint(1, 4), 0)
    w.order(day + timedelta(1), rng.randint(1, 4), 0)


def _rivals(rng, w):
    """Orders on one day, and on days near it, that can't all be served."""
    stock = rng.randint(8, 15)
    w.batch(w.before(12), stock, w.count + timedelta(rng.randint(0, 9)))
    day = rng.randint(2, 9)
    for _ in range(2):
        w.order(w.before(day), rng.randint(stock // 2 + 1, stock), 0)
    w.order(w.before(day - 1), rng.randint(1, stock // 2), 0)
    w.order(w.before(day + 1), rng.randint(1, stock // 2), 0)


def _count_day(rng, w):
    """Orders just before, on and after the day of the count."""
    w.batch(w.before(9), rng.randint(15, 30), rng.choice([None, w.before(1), w.count]))
    for days in (1, 0, -1):
        w.order(w.before(days), rng.randint(1, 5), 0)


def _mixed(rng, w, batches=(3, 5), orders=(4, 7), top=10):
    """Few days and small amounts, so that much falls together."""
    lasts = [None, _month_of(w.count), _final(w.count), w.before(rng.randint(0, 5)),
             w.count + timedelta(rng.randint(0, 10))]
    for _ in range(rng.randint(*batches)):
        hold = (None, None)
        if rng.random() < 0.3:
            start = w.before(rng.randint(1, 9))
            hold = start, rng.choice([None, start + timedelta(rng.randint(1, 5))])
        w.batch(w.before(rng.randint(3, 12)), rng.randint(1, top), rng.choice(lasts), hold)
    for _ in range(rng.randint(*orders)):
        w.order(w.before(rng.randint(1, 10)), rng.randint(1, top), rng.choice([0, 0, rng.randint(0, 12)]))


def _large(rng, w):
    for name in rng.sample(NAMES, 3):
        w.product = name
        _mixed(rng, w, (8, 25), (10, 30), rng.choice([20, 10_000]))

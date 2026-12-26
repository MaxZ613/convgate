"""What must hold for every right answer. The kinds 1, 2 and 3 are those of BRIEF.md; quotes are from spec.md."""
import json
from calendar import monthrange
from collections import Counter
from datetime import date

LOW, HIGH = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
COLUMNS = ("on_hand", "expiring", "expired")
FREE = {"held_from": None, "held_until": None}


def number(text):
    return date.fromisoformat(text).toordinal()


def text(day):
    return str(date.fromordinal(day))


def month_end(year, month):
    return date(year, month, monthrange(year, month)[1]).toordinal()


def last_day(expires):
    """The day meant by `expires`; later than any day for null."""
    if expires is None:
        return HIGH * 10
    return month_end(int(expires[:4]), int(expires[5:])) if len(expires) == 7 else number(expires)


# ---------------------------------------------------------------- one output


def check(data, output):
    return _shape(data, output) or _entries(data, output["orders"]) or _amounts(data, output)


def _whole(value):
    return type(value) is int and value >= 0


def _shape(data, output):
    # Kind 1, shape: "Objects have exactly the keys shown. Numbers are integers".
    if type(output) is not dict or set(output) != {"orders", "stock"}:
        return "the output does not have exactly the keys orders and stock"
    if type(output["orders"]) is not list or type(output["stock"]) is not list:
        return "orders or stock is not a list"
    # Kind 1, length: "one entry per order".
    if len(output["orders"]) != len(data["orders"]):
        return "not one entry per order"
    for entry in output["orders"]:
        if entry is None:
            continue
        if type(entry) is not list or any(type(part) is not dict or set(part) != {"id", "units"} for part in entry):
            return "an entry is neither null nor a list of objects with id and units"
        if any(type(part["id"]) is not str or not _whole(part["units"]) or part["units"] == 0 for part in entry):
            return "a part of an entry does not have a text as id and a whole number above 0 as units"
    for row in output["stock"]:
        if type(row) is not dict or set(row) != {"product", *COLUMNS} or type(row["product"]) is not str:
            return "a stock entry does not have the right keys"
        if not all(_whole(row[column]) for column in COLUMNS):
            return "a number in stock is not a whole number from 0"
    # Kind 1, order, no repeats, names: "one entry for every product that occurs in batches, in ascending order".
    names = [row["product"] for row in output["stock"]]
    if any(a >= b for a, b in zip(names, names[1:])):
        return "stock is not in ascending order of product, or repeats one"
    if set(names) != {batch["product"] for batch in data["batches"]}:
        return "the products in stock are not those of the batches"
    return None


def _entries(data, entries):
    batches = {batch["id"]: batch for batch in data["batches"]}
    pairs = list(zip(data["orders"], entries))
    # Kind 1, order: an order that was not handled is never dated before or on the day of one that was
    # ("Orders dated `count_on` or later are not handled at all").
    handled = [order["date"] for order, entry in pairs if entry is not None]
    if handled and any(entry is None and order["date"] <= max(handled) for order, entry in pairs):
        return "an order was not handled, though one of the same day or later was"
    for order, entry in pairs:
        if not entry:
            continue
        ids = [part["id"] for part in entry]
        # Kind 1, names and no repeats: "An order can use a batch of its product".
        if len(set(ids)) < len(ids):
            return "an entry repeats a batch"
        if any(name not in batches or batches[name]["product"] != order["product"] for name in ids):
            return "an entry has a batch that does not exist or is of another product"
        # Kind 2, a total: the parts of an order that was not turned down add up to the units ordered.
        if sum(part["units"] for part in entry) != order["units"]:
            return "the parts of an entry do not add up to the units ordered"
        # Kind 1, order: "These batches are put in sequence by their last day, the earliest first".
        lasts = [last_day(batches[name]["expires"]) for name in ids]
        if lasts != sorted(lasts):
            return "the batches of an entry are not in the sequence of their last days"
        day = order["date"]
        for name, last in zip(ids, lasts):
            batch = batches[name]
            # Kind 1, a bound: "A batch received on one day can be used for orders from the next day on".
            if batch["received"] >= day:
                return "an order uses a batch that had not arrived the day before"
            # Kind 1, a bound: "its last day is at least `min_days` days after the day of the order".
            if last - number(day) < order["min_days"]:
                return "an order uses a batch that does not keep long enough"
            # Kind 1, a bound: "is not on hold on the day of the order".
            if batch["held_from"] and batch["held_from"] <= day and (
                    batch["held_until"] is None or day < batch["held_until"]):
                return "an order uses a batch on hold"
    return None


def _amounts(data, output):
    units = {batch["id"]: batch["units"] for batch in data["batches"]}
    taken = Counter()
    pairs = sorted(zip(data["orders"], output["orders"]), key=lambda pair: pair[0]["date"])
    for order, entry in pairs:
        for place, part in enumerate(entry or []):
            before = units[part["id"]] - taken[part["id"]]
            taken[part["id"]] += part["units"]
            # Kind 2, a total: no more is taken from a batch than it holds.
            if taken[part["id"]] > units[part["id"]]:
                return "more is taken from a batch than it holds"
            # Kind 2, a total: "using up each one before going on to the next".
            if place < len(entry) - 1 and taken[part["id"]] != units[part["id"]]:
                return "an order goes on to the next batch before using up one"
            # Kind 1, a bound: "it is taken from a single batch if one of them has enough units left for all of it".
            if len(entry) > 1 and before >= order["units"]:
                return "an order is split, though one of its batches had enough units left"
    arrived, everything, gone = Counter(), Counter(), Counter()
    for batch in data["batches"]:
        everything[batch["product"]] += batch["units"]
        gone[batch["product"]] += taken[batch["id"]]
        if batch["received"] < data["count_on"]:
            arrived[batch["product"]] += batch["units"]
    for row in output["stock"]:
        # Kind 1, a bound: "`expiring` units are also part of `on_hand`".
        if row["expiring"] > row["on_hand"]:
            return "more units are expiring than on hand"
        total = row["on_hand"] + row["expired"] + gone[row["product"]]
        # Kind 2, a total: units taken and units in stock are never more than the units of all batches.
        if total > everything[row["product"]]:
            return "units taken and units in stock are more than all batches hold"
        # Kind 2, a total: what arrived before the count was taken, is on hand or is expired
        # ("It covers the batches received before that day").
        if total != arrived[row["product"]]:
            return "units taken and units in stock are not the units that arrived before the count"
    return None


# ---------------------------------------------------------------- changed inputs


def changes(data, rng):
    """Each name is a word and, as JSON, the effect that the change must have."""
    made = [_new_products(data, rng), _no_use(data, rng), _same_meaning(data, rng)]
    return [(f"{word} {json.dumps(effect)}", changed) for word, effect, changed in made]


def compare(name, data, output, changed, changed_output):
    word, effect = name.split(" ", 1)
    judge = _compare_same if word == "same-meaning" else _compare_added
    return judge(json.loads(effect), output, changed_output)


def _stock(output):
    return {row["product"]: [row[column] for column in COLUMNS] for row in output["stock"]}


def _compare_added(effect, output, changed_output):
    """Kind 3: the added items have the stated effect, and every other order and product keeps its answer."""
    added = {int(place): entry for place, entry in effect["orders"].items()}
    others = [entry for place, entry in enumerate(changed_output["orders"]) if place not in added]
    if others != output["orders"]:
        return "added items changed the answer to another order"
    for place, entry in added.items():
        if changed_output["orders"][place] != entry:
            return f"added order {place}: not {json.dumps(entry)}"
    before, after = _stock(output), _stock(changed_output)
    for product, row in after.items():
        more = [a - b for a, b in zip(row, before.get(product, [0, 0, 0]))]
        if more != effect["stock"].get(product, [0, 0, 0]):
            return f"added items changed the stock of {product} by {more}"
    return None


def _merge(rng, old, new):
    """Both lists in one, each in its own order, and the places of the new items."""
    places = sorted(rng.sample(range(len(old) + len(new)), len(new)))
    merged, rest = [], iter(old)
    fresh = dict(zip(places, new))
    for place in range(len(old) + len(new)):
        merged.append(fresh[place] if place in fresh else next(rest))
    return merged, places


def _fresh(rng, used):
    """A name that is not used yet."""
    while True:
        name = rng.choice(["a", "b", "a-", "z", "0", "-", ""]) + str(rng.randint(1, 1500)) + rng.choice(["", "", "-", "x"])
        if name not in used:
            used.add(name)
            return name


def _printed(rng, last):
    """`last` as text. "If only a month is printed, it is the final day of that month"."""
    if last is None:
        return None
    day = text(last)
    return day[:7] if last == month_end(int(day[:4]), int(day[5:7])) and rng.random() < 0.6 else day


def _counted(data, batch, units):
    """Effect on the stock of units left in an added batch, as the section "Stock count" states it."""
    count_on, last = number(data["count_on"]), last_day(batch["expires"])
    if number(batch["received"]) >= count_on:
        return [0, 0, 0]
    if last < count_on:
        return [0, 0, units]
    return [units, units if last < count_on + data["warn_days"] else 0, 0]


def _add(data, rng, batches, orders):
    """`batches` as (batch, units left in it), `orders` as (order, its entry)."""
    stock = {}
    for batch, left in batches:
        row = stock.setdefault(batch["product"], [0, 0, 0])
        stock[batch["product"]] = [a + b for a, b in zip(row, _counted(data, batch, left))]
    changed = {**data}
    changed["batches"], _ = _merge(rng, data["batches"], [batch for batch, _ in batches])
    changed["orders"], places = _merge(rng, data["orders"], [order for order, _ in orders])
    return {"orders": {place: entry for place, (_, entry) in zip(places, orders)}, "stock": stock}, changed


# ---- Change 1: small groups of batches and orders of a product that is new, so nothing else may change.


class _Group:
    """Batches and orders of one new product. Days are numbers; a day outside 2000 to 2099 makes the group unfit."""

    def __init__(self, data, rng, ids, products):
        self.data, self.rng, self.ids = data, rng, ids
        self.product, self.batches, self.orders, self.fits = _fresh(rng, products), [], [], True
        self.count_on = number(data["count_on"])

    def day(self, day):
        self.fits = self.fits and LOW <= day <= HIGH
        return text(day) if LOW <= day <= HIGH else text(LOW)

    def batch(self, units, received, last, left, held=None, until=None):
        name = _fresh(self.rng, self.ids)
        if last is not None:
            self.day(last)
        self.batches.append(({
            "id": name, "product": self.product, "received": self.day(received), "units": units,
            "expires": _printed(self.rng, last) if self.fits else None,
            "held_from": None if held is None else self.day(held),
            "held_until": None if until is None else self.day(until),
        }, left))
        return name

    def order(self, day, units, entry, min_days=0):
        self.fits = self.fits and 0 <= min_days <= 1000
        entry = entry and [{"id": name, "units": part} for name, part in entry]
        self.orders.append(({"product": self.product, "date": self.day(day), "units": units, "min_days": min_days}, entry))

    def later(self, day):
        """A last day after `day`, often the end of a month."""
        if self.rng.random() < 0.5 and day + 400 <= HIGH:
            at = date.fromordinal(day + self.rng.randint(0, 360))
            return month_end(at.year, at.month)
        return day + self.rng.randint(0, 60)


# Kind 3: "A batch received on one day can be used for orders from the next day on".
def _arrival(g, rng):
    day, units = g.count_on - rng.randint(2, 9), rng.randint(1, 9)
    name = g.batch(units, day, g.later(day + 1), 0)
    g.order(day, units, [])
    g.order(day + 1, units, [(name, units)])


# Kind 3: "its last day is at least `min_days` days after the day of the order"; "can still be used on its last day".
def _keeping(g, rng):
    day, units = g.count_on - rng.randint(1, 9), rng.randint(1, 9)
    last = day if rng.random() < 0.3 else g.later(day)
    name = g.batch(units, day - rng.randint(1, 9), last, 0)
    g.order(day, units, [], last - day + 1)
    g.order(day, units, [(name, units)], last - day)


# Kind 3: "Batches that don't expire meet any `min_days`".
def _lasting(g, rng):
    day, units = g.count_on - rng.randint(1, 9), rng.randint(1, 9)
    name = g.batch(units + 1, day - 1, None, 1)
    g.order(day, units, [(name, units)], rng.choice([1000, 1000, 400]))


# Kind 3: "`held_from` is the first day of the hold, and `held_until` is the day on which the batch is released and
# can be used again".
def _hold(g, rng):
    until = g.count_on - rng.randint(1, 5)
    held = until - rng.randint(1, 6)
    units = rng.randint(2, 9)
    name = g.batch(units, held - rng.randint(2, 5), g.later(until), 0, held, until)
    g.order(held - 1, 1, [(name, 1)])
    g.order(held, 1, [])
    g.order(until - 1, 1, [])
    g.order(until, units - 1, [(name, units - 1)])
    rng.shuffle(g.orders)


# Kind 3: "If `held_from` is given and `held_until` is `null`, the batch has not been released and stays on hold".
def _open_hold(g, rng):
    day, units = g.count_on - rng.randint(1, 5), rng.randint(1, 9)
    held = day - rng.choice([0, 1, 7, 40])
    g.batch(units, held - rng.randint(0, 5) - 1, rng.choice([None, g.later(day)]), units, held)
    g.order(day, units, [])


# Kind 3: "An order for more units than all these batches hold together is turned down", where "these" leaves out a batch
# that is on hold, arrives that day or does not keep long enough.
def _out_of_reach(g, rng):
    day, few, many = g.count_on - rng.randint(1, 9), rng.randint(1, 9), rng.randint(1, 20)
    last = g.later(day + 1)
    how = rng.choice(["held", "arrives", "short"])
    name = g.batch(few, day - 2, last, 0)
    g.batch(many, day if how == "arrives" else day - 3, last - 1 if how == "short" else last, many,
            day if how == "held" else None, day + 1 if how == "held" else None)
    rng.shuffle(g.batches)
    g.order(day, few + 1, [], last - day)
    g.order(day, few, [(name, few)], last - day)


# Kind 3: "in sequence by their last day, the earliest first. Batches that don't expire come at the end", and "If several
# do, the first of them in the sequence is used".
def _earliest(g, rng):
    day, units = g.count_on - rng.randint(1, 9), rng.randint(1, 5)
    last = g.later(day + 1) - rng.randint(0, 1)
    first = g.batch(units + 6, day - 1, last, 6)
    g.batch(units, day - 5, last + rng.choice([1, 1, 30]), units)
    g.batch(units + 1, day - 7, None, units + 1)
    rng.shuffle(g.batches)
    g.order(day, units, [(first, units)])


# Kind 3: "Among batches with the same last day, and among those that don't expire, the one with the fewest units left
# ... comes first".
def _fewest(g, rng):
    day, few, more = g.count_on - rng.randint(1, 9), rng.randint(2, 6), rng.randint(1, 5)
    last = rng.choice([None, g.later(day), g.later(day)])
    g.batch(few + more, day - rng.randint(1, 9), last, few + more)
    first = g.batch(few, day - rng.randint(1, 9), last, few - 1)
    if rng.random() < 0.3:
        g.batches.reverse()
    g.order(day, 1, [(first, 1)])


# Kind 3: "the fewest units left at that moment": an order that only the larger batch can fill leaves it the smaller one.
def _at_that_moment(g, rng):
    day, few = g.count_on - rng.randint(2, 9), rng.randint(3, 8)
    last, left, extra = rng.choice([None, g.later(day + 1)]), rng.randint(1, few - 1), rng.randint(1, 3)
    more = few + left + extra
    g.batch(few, day - rng.randint(1, 9), last, few)
    name = g.batch(more, day - rng.randint(1, 9), last, left - 1)
    if rng.random() < 0.3:
        g.batches.reverse()
    g.order(day, few + extra, [(name, few + extra)])
    g.order(day + rng.randint(0, 1), 1, [(name, 1)])


# Kind 3: "if that is equal too, the one listed first in `batches`".
def _listed_first(g, rng):
    day, units = g.count_on - rng.randint(1, 9), rng.randint(2, 9)
    last = rng.choice([None, g.later(day)])
    names = [g.batch(units, day - rng.randint(1, 9), last, left) for left in (units - 1, units, units)]
    g.order(day, 1, [(names[0], 1)])


# Kind 3: "it is taken from a single batch if one of them has enough units left for all of it. If several do, the first of
# them in the sequence is used".
def _single(g, rng):
    day, units = g.count_on - rng.randint(1, 9), rng.randint(2, 9)
    last, spare = g.later(day), rng.randint(1, 5)
    g.batch(units - 1, day - 1, last, units - 1)
    name = g.batch(units + spare, day - 2, last + 1, spare)
    g.batch(units, day - 3, last + 2, units)
    rng.shuffle(g.batches)
    g.order(day, units, [(name, units)])


# Kind 3: "If none does, the order is taken from the batches in sequence, using up each one before going on to the next".
def _split(g, rng):
    day, one, two = g.count_on - rng.randint(1, 9), rng.randint(2, 9), rng.randint(2, 9)
    last = g.later(day)
    names = [g.batch(one, day - 1, last, 0), g.batch(two, day - 2, last + 1, 0)]
    three = rng.randint(2, one + two)
    names.append(g.batch(three, day - 3, last + 2, three - 1))
    g.batch(1, day - 4, None, 1)
    rng.shuffle(g.batches)
    g.order(day, one + two + 1, list(zip(names, (one, two, 1))))


# Kind 3: the same rule, with "the one with the fewest units left ... comes first" for equal last days.
def _split_equal(g, rng):
    day, few, more = g.count_on - rng.randint(1, 9), rng.randint(2, 5), rng.randint(6, 9)
    last = rng.choice([None, g.later(day)])
    second = g.batch(more, day - 2, last, 1)
    first = g.batch(few, day - 1, last, 0)
    g.order(day, few + more - 1, [(first, few), (second, more - 1)])


# Kind 3: "An order for more units than all these batches hold together is turned down. It takes nothing from stock".
def _turned_down(g, rng):
    day, one, two = g.count_on - rng.randint(2, 9), rng.randint(1, 9), rng.randint(1, 9)
    last = g.later(day + 1)
    names = [g.batch(one, day - 1, last, 0), g.batch(two, day - 1, last + 1, 0)]
    rng.shuffle(g.batches)
    g.order(day, one + two + 1, [])
    g.order(day + rng.randint(0, 1), one + two, [(names[0], one), (names[1], two)])


# Kind 3: "Orders are handled by date, the earliest first. Orders with the same date are handled in the order in which
# they are listed".
def _by_date(g, rng):
    day, units = g.count_on - rng.randint(2, 9), rng.randint(2, 9)
    name = g.batch(units, day - 1, g.later(day + 1), 0)
    g.order(day + 1, 1, [])
    g.order(day, units, [(name, units)])
    g.order(day, rng.choice([1, units]), [])


# Kind 3: "Orders dated `count_on` or later are not handled at all", and their entry is `null`.
def _at_the_count(g, rng):
    units = rng.randint(1, 9)
    name = g.batch(units + 5, g.count_on - rng.randint(2, 9), g.later(g.count_on), 5)
    g.order(g.count_on, 1, None)
    g.order(g.count_on - 1, units, [(name, units)])
    g.order(g.count_on + rng.randint(1, 9), 1, None)
    rng.shuffle(g.orders)


# Kind 3: one batch that no order asks for, and the column of the section "Stock count" that its units belong to.
def _only_counted(received, last):
    def group(g, rng):
        units, end = rng.randint(1, 50), last(g.count_on, g.data["warn_days"])
        arrived = g.count_on + received
        held = rng.choice([None, None, g.count_on - 1, g.count_on])
        g.batch(units, arrived, end, units, held, held and rng.choice([None, held + 2]))
    return group


GROUPS = [
    _arrival, _keeping, _keeping, _lasting, _hold, _open_hold, _out_of_reach, _earliest, _fewest, _at_that_moment,
    _listed_first, _single, _split, _split_equal, _turned_down, _by_date, _at_the_count,
    # "It covers the batches received before that day".
    _only_counted(0, lambda count_on, warn: count_on + warn + 5), _only_counted(-1, lambda count_on, warn: None),
    # "Units left in a batch whose last day is before `count_on` are expired".
    _only_counted(-3, lambda count_on, warn: count_on - 1), _only_counted(-3, lambda count_on, warn: count_on),
    # "one of the `warn_days` days that begin with `count_on` itself".
    _only_counted(-3, lambda count_on, warn: count_on + warn - 1),
    _only_counted(-3, lambda count_on, warn: count_on + warn),
]


def _new_products(data, rng):
    ids = {batch["id"] for batch in data["batches"]}
    products = {item["product"] for item in data["batches"] + data["orders"]}
    batches, orders = [], []
    for build in rng.sample(GROUPS, len(GROUPS)):
        group = _Group(data, rng, ids, products)
        build(group, rng)
        if (group.fits and group.batches and len(data["batches"]) + len(batches) + len(group.batches) <= 100
                and len(data["orders"]) + len(orders) + len(group.orders) <= 100):
            batches += group.batches
            orders += group.orders
    return "new-products", *_add(data, rng, batches, orders)


# ---- Change 2: batches of the products already there that no order can use, and orders that take nothing.


def _no_use(data, rng):
    count_on = number(data["count_on"])
    ids = {batch["id"] for batch in data["batches"]}
    products = sorted({batch["product"] for batch in data["batches"]})
    names = {item["product"] for item in data["batches"] + data["orders"]}
    batches, orders = [], []

    def batch(product, received, last, held=None, until=None):
        if len(data["batches"]) + len(batches) < 100 and all(
                LOW <= day <= HIGH for day in (received, last, held, until) if day is not None):
            units = rng.choice([1, rng.randint(1, 20), rng.randint(20, 60)])
            batches.append(({
                "id": _fresh(rng, ids), "product": product, "received": text(received), "units": units,
                "expires": _printed(rng, last), "held_from": held and text(held), "held_until": until and text(until),
            }, units))

    def order(product, day, units, entry):
        if len(data["orders"]) + len(orders) < 100 and LOW <= day <= HIGH and units <= 10_000:
            orders.append(({"product": product, "date": text(day), "units": units, "min_days": 0}, entry))

    for product in rng.sample(products, min(3, len(products))):
        handled = [(number(o["date"]), o["min_days"]) for o in data["orders"]
                   if o["product"] == product and number(o["date"]) < count_on]
        # Kind 3: "It covers the batches received before that day": one received on `count_on` has no effect.
        batch(product, count_on, count_on + rng.randint(0, 9))
        if not handled:
            continue
        first, final = min(handled)[0], max(handled)[0]
        soon = rng.choice([final, final + 1, count_on, count_on + rng.randint(0, 40)])
        # Kind 3: received on the day of the product's last order, so it is for none and only counts as stock.
        batch(product, final, soon)
        # Kind 3: on hold from the day of the product's first order until after its last, so it only counts as stock.
        batch(product, first - rng.randint(1, 5), soon, first, rng.choice([None, final + 1, final + 1]))
        # Kind 3: one day short of what every order of the product asks for, so it only counts as stock.
        batch(product, first - rng.randint(1, 5), min(day + keep for day, keep in handled) - 1)
        # Kind 3: "An order for more units than all these batches hold together is turned down. It takes nothing".
        total = sum(b["units"] for b in data["batches"] + [b for b, _ in batches] if b["product"] == product)
        order(product, rng.choice(handled)[0], total + 1, [])
        # Kind 3: "Orders dated `count_on` or later are not handled at all".
        order(product, count_on + rng.choice([0, 0, 1]), rng.randint(1, 5), None)
    # Kind 3: an order for a product that no batch has is turned down, and adds no stock entry.
    if rng.random() < 0.5:
        order(_fresh(rng, names), count_on - 1, 1, [])
    return "no-use", *_add(data, rng, batches, orders)


# ---- Change 3: the same storeroom, written differently.


def _same_meaning(data, rng):
    batches, orders = [dict(b) for b in data["batches"]], [dict(o) for o in data["orders"]]
    # Kind 3, a shift: all days move by the same number, and only distances between days matter. A month becomes its
    # final day first ("If only a month is printed, it is the final day of that month"), and the end of a month may
    # become a month.
    lasts = [None if b["expires"] is None else last_day(b["expires"]) for b in batches]
    days = [number(data["count_on"]), *(number(o["date"]) for o in orders), *(last for last in lasts if last)]
    days += [number(b[key]) for b in batches for key in ("received", "held_from", "held_until") if b[key]]
    low, high = max(LOW - min(days), -800), min(HIGH - max(days), 800)
    shift = 0 if rng.random() < 0.3 else rng.randint(low, high)
    for b, last in zip(batches, lasts):
        b["expires"] = _printed(rng, last and last + shift)
        for key in ("received", "held_from", "held_until"):
            b[key] = b[key] and text(number(b[key]) + shift)
    for o in orders:
        o["date"] = text(number(o["date"]) + shift)
    # Kind 3, a scale: all units times the same factor.
    factor = rng.randint(1, max(1, min(7, 10_000 // max([1, *(item["units"] for item in batches + orders)]))))
    for item in batches + orders:
        item["units"] *= factor
    # Kind 3, a new order: batches count by their place only among those of one product with the same last day, and
    # orders only among those of one product with the same date.
    batch_places = _shuffled(rng, [(b["product"], last) for b, last in zip(batches, lasts)])
    order_places = _shuffled(rng, [(o["product"], o["date"]) for o in orders])
    # Kind 3, new names: ids and products are names and nothing more; stock is sorted by the new ones.
    ids, products, used = {}, {}, set()
    for b in batches:
        ids[b["id"]] = _fresh(rng, used)
        b["id"] = ids[b["id"]]
    used = set()
    for item in batches + orders:
        if item["product"] not in products:
            products[item["product"]] = _fresh(rng, used)
        item["product"] = products[item["product"]]
    changed = {"batches": [batches[i] for i in batch_places], "orders": [orders[i] for i in order_places],
               "count_on": text(number(data["count_on"]) + shift), "warn_days": data["warn_days"]}
    return "same-meaning", {"orders": order_places, "ids": ids, "products": products, "factor": factor}, changed


def _shuffled(rng, keys):
    """The places 0, 1, ... in a new order in which places with equal keys keep theirs."""
    places = rng.sample(range(len(keys)), len(keys))
    rest = {}
    for place, key in enumerate(keys):
        rest.setdefault(key, []).append(place)
    queues = {key: iter(group) for key, group in rest.items()}
    return [next(queues[keys[place]]) for place in places]


def _compare_same(effect, output, changed_output):
    """Kind 3: the same answer, in the new order, with the new names, times the factor."""
    ids, products, factor = effect["ids"], effect["products"], effect["factor"]
    for place, old in enumerate(effect["orders"]):
        entry = output["orders"][old]
        entry = entry and [{"id": ids[part["id"]], "units": part["units"] * factor} for part in entry]
        if changed_output["orders"][place] != entry:
            return f"the same storeroom, written differently, gives another answer to order {old}"
    stock = {products[product]: [n * factor for n in row] for product, row in _stock(output).items()}
    if _stock(changed_output) != stock:
        return "the same storeroom, written differently, gives another stock"
    return None

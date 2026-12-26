"""What must hold for every right answer, and changes of an input whose effect on the answer the spec states."""
from calendar import monthrange
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date

FIRST, FINAL = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
CHANGES_EACH = 4


class Unfit(Exception):
    """The change does not fit the input."""


def _day(text):
    """The number of a day. A month stands for its final day."""
    if len(text) == 7:
        text += f"-{monthrange(int(text[:4]), int(text[5:]))[1]}"
    return date.fromisoformat(text).toordinal()


def _text(day):
    if not FIRST <= day <= FINAL:
        raise Unfit
    return str(date.fromordinal(day))


def _printed(day, rng):
    """A last day as a batch may show it: at the end of a month, also as the month."""
    text = _text(day)
    return text[:7] if _day(text[:7]) == day and rng.random() < 0.6 else text


# ---------------------------------------------------------------------------------------------------------------- check

def check(data, output):
    return _shape(data, output) or _entries(data, output) or _amounts(data, output)


def _shape(data, output):
    # Kind 1, shape: "Objects have exactly the keys shown. Numbers are integers"; one entry per order.
    if type(output) is not dict or set(output) != {"orders", "stock"}:
        return "the output does not have exactly the keys orders and stock"
    if type(output["orders"]) is not list or len(output["orders"]) != len(data["orders"]):
        return "orders does not have one entry per order"
    for entry in output["orders"]:
        if entry is None:
            continue
        if type(entry) is not list:
            return "an entry of orders is neither a list nor null"
        for part in entry:
            if type(part) is not dict or set(part) != {"id", "units"} or type(part["id"]) is not str:
                return "a part of an order does not have the keys and types shown"
            if type(part["units"]) is not int or part["units"] < 1:
                return "the units taken from a batch are not a whole number above 0"
    if type(output["stock"]) is not list:
        return "stock is not a list"
    for row in output["stock"]:
        if type(row) is not dict or set(row) != {"product", "on_hand", "expiring", "expired"}:
            return "an entry of stock does not have exactly the keys shown"
        if any(type(row[key]) is not int or row[key] < 0 for key in ("on_hand", "expiring", "expired")):
            return "a number in stock is not a whole number from 0"
        # Kind 1, bound: "expiring units are also part of on_hand".
        if row["expiring"] > row["on_hand"]:
            return "more units expiring than on hand"
    # Kind 1, names, order, no repeats: one entry for every product that occurs in batches, ascending.
    if [row["product"] for row in output["stock"]] != sorted({batch["product"] for batch in data["batches"]}):
        return "stock does not have one entry for every product of the batches, in ascending order"
    return None


def _entries(data, output):
    batches = {batch["id"]: batch for batch in data["batches"]}
    for order, entry in zip(data["orders"], output["orders"]):
        if not entry:
            continue
        day = _day(order["date"])
        # Kind 1: "Orders dated count_on or later are not handled at all", so nothing is taken for them.
        if day >= _day(data["count_on"]):
            return "units taken for an order dated count_on or later"
        # Kind 1, names that occur in the input, no repeats.
        names = [part["id"] for part in entry]
        if len(set(names)) < len(names) or not set(names) <= set(batches):
            return "an order names a batch twice or one that does not exist"
        used = [batches[name] for name in names]
        for batch in used:
            # Kind 1: "An order can use a batch of its product".
            if batch["product"] != order["product"]:
                return "an order was taken from a batch of another product"
            # Kind 1, bound: "A batch received on one day can be used for orders from the next day on".
            if _day(batch["received"]) >= day:
                return "an order was taken from a batch that could not be used yet"
            # Kind 1, bound: the last day of a batch used is at least min_days days after the day of the order.
            if batch["expires"] is not None and _day(batch["expires"]) < day + order["min_days"]:
                return "an order was taken from a batch that does not keep long enough"
            # Kind 1: a batch used is "not on hold on the day of the order"; held_until is the day of release.
            if batch["held_from"] is not None and _day(batch["held_from"]) <= day and (
                    batch["held_until"] is None or day < _day(batch["held_until"])):
                return "an order was taken from a batch on hold"
        # Kind 1, order: batches are listed as used, the earliest last day first, those that don't expire at the end.
        lasts = [FINAL + 1 if batch["expires"] is None else _day(batch["expires"]) for batch in used]
        if lasts != sorted(lasts):
            return "the batches of an order are not in sequence by their last day"
    return None


def _amounts(data, output):
    left = {batch["id"]: batch["units"] for batch in data["batches"]}
    product = {batch["id"]: batch["product"] for batch in data["batches"]}
    last = {batch["id"]: FINAL + 1 if batch["expires"] is None else _day(batch["expires"]) for batch in data["batches"]}
    listed = {batch["id"]: place for place, batch in enumerate(data["batches"])}
    for place in sorted(range(len(data["orders"])), key=lambda i: data["orders"][i]["date"]):
        entry, units = output["orders"][place], data["orders"][place]["units"]
        if not entry:
            continue
        # Kind 2: the parts of an order that is not turned down add up to its units.
        if sum(part["units"] for part in entry) != units:
            return "the parts of an order do not add up to its units"
        # Kind 1, bound: an order is only split if no single batch has enough units left for all of it.
        if len(entry) > 1 and any(left[part["id"]] >= units for part in entry):
            return "an order was split although one of the batches it used had enough"
        # Kind 1, order: among batches used with the same last day, the one with the fewest units left at that moment comes
        # first; if that is equal too, the one listed first.
        ranks = [(last[part["id"]], left[part["id"]], listed[part["id"]]) for part in entry]
        if any(a[0] == b[0] and a > b for a, b in zip(ranks, ranks[1:])):
            return "batches of an order with the same last day are not in sequence"
        for part in entry:
            left[part["id"]] -= part["units"]
            # Kind 2: no more units leave a batch than it had.
            if left[part["id"]] < 0:
                return "more units taken from a batch than it had"
        # Kind 2: a split order uses up "each one before going on to the next".
        if any(left[part["id"]] for part in entry[:-1]):
            return "an order went on to another batch before the one before was used up"
    # Kind 2: units of the batches received before count_on = units taken + on hand + expired, for each product.
    total = Counter()
    for batch in data["batches"]:
        if _day(batch["received"]) < _day(data["count_on"]):
            total[product[batch["id"]]] += left[batch["id"]]
    for row in output["stock"]:
        if row["on_hand"] + row["expired"] != total[row["product"]]:
            return "units received, units taken and units in stock do not add up"
    return None


# -------------------------------------------------------------------------------------------------------------- changes

def changes(data, rng):
    makers = [rearranged, days_moved, days_shifted, later_orders_removed, batches_added, orders_added, last_orders_added]
    rng.shuffle(makers)
    made = []
    for make in makers:
        if len(made) == CHANGES_EACH:
            break
        try:
            changed = make(deepcopy(data), rng)
        except Unfit:
            continue
        if len(changed["batches"]) <= 100 and len(changed["orders"]) <= 100:
            made.append((make.__name__, changed))
    return made


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, output, changed, changed_output)


def _handled(data, product=None):
    """The orders before count_on, of one product or of all."""
    return [o for o in data["orders"] if o["date"] < data["count_on"] and product in (None, o["product"])]


def _same(data, output, changed, changed_output):
    return None if changed_output == output else "a change without effect changed the answer"


# Kind 3, new names and a new order: names only identify, `batches` and `orders` "are in no particular order". Only the
# places of batches with the same product and last day, and of orders with the same date and product, matter, and those
# stay in the order they had. The answer moves along with the names and places.
FLIP = str.maketrans("abcdefghijklmnopqrstuvwxyz0123456789", "zyxwvutsrqponmlkjihgfedcba9876543210")


def _mixed(rows, key, rng):
    """In a random order, but rows with the same key keep theirs."""
    keys = [key(row) for row in rows]
    rng.shuffle(keys)
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    waiting = {k: iter(group) for k, group in groups.items()}
    return [next(waiting[k]) for k in keys]


def rearranged(data, rng):
    data["batches"] = _mixed(data["batches"], lambda b: (b["product"], b["expires"] and _day(b["expires"])), rng)
    data["orders"] = _mixed(data["orders"], lambda o: (o["date"], o["product"]), rng)
    for row in data["batches"] + data["orders"]:
        row["product"] = row["product"].translate(FLIP)
    for batch in data["batches"]:
        batch["id"] = batch["id"].translate(FLIP)
    return data


def _by_order(orders, entries):
    """The entries by order. Orders that are the same in everything are told apart by which comes first."""
    seen, found = Counter(), {}
    for order in zip(orders, entries):
        key = tuple(sorted(order[0].items()))
        found[key, seen[key]] = order[1]
        seen[key] += 1
    return found


def _compare_rearranged(data, output, changed, changed_output):
    orders = [{**order, "product": order["product"].translate(FLIP)} for order in data["orders"]]
    entries = [entry and [{**part, "id": part["id"].translate(FLIP)} for part in entry] for entry in output["orders"]]
    if _by_order(orders, entries) != _by_order(changed["orders"], changed_output["orders"]):
        return "other names and places changed what orders are taken from"
    rows = [{**row, "product": row["product"].translate(FLIP)} for row in output["stock"]]
    if sorted(rows, key=lambda row: row["product"]) != changed_output["stock"]:
        return "other names and places changed the stock"
    return None


# Kind 3, no effect: a day is moved, but stays on the same side of every day the spec compares it with.
# - received: an order needs a later day, and so does the count.
# - held_from, held_until: held_from is the first day on hold, held_until the first one not on hold; only days of handled
#   orders of the product matter, also for a hold that is added or taken away.
# - last day: against the order's day + min_days, count_on, count_on + warn_days, and the other last days of the product.
# - min_days: against the last days of the product's batches.
# - count_on and warn_days: count_on against orders, arrivals and last days; the end of the warning period against last days.
def _within(value, marks, rng, low=None):
    """Another value that is >= the same marks as `value`: mostly the first or the last such value."""
    lowest = max([m for m in marks if m <= value], default=value - rng.randint(0, 20))
    highest = min([m for m in marks if m > value], default=value + 1 + rng.randint(0, 20)) - 1
    if low is not None:
        lowest = max(lowest, low)
    return rng.choice([lowest, lowest, highest, highest, rng.randint(lowest, highest)])


def days_moved(data, rng):
    steps = [_move_arrivals, _move_holds, _move_last_days, _move_min_days, _move_count]
    rng.shuffle(steps)
    for step in steps:
        step(data, rng)
    return data


def _set_day(row, key, day):
    if FIRST <= day <= FINAL:
        row[key] = _text(day)


def _move_arrivals(data, rng):
    for batch in data["batches"]:
        days = [_day(o["date"]) for o in _handled(data, batch["product"])] + [_day(data["count_on"])]
        _set_day(batch, "received", _within(_day(batch["received"]), days, rng))


def _move_holds(data, rng):
    for batch in data["batches"]:
        days = sorted({_day(o["date"]) for o in _handled(data, batch["product"])})
        after = [day + 1 for day in days]  # a first day X is after an order's day D if X >= D + 1
        if batch["held_from"] is None:
            if rng.random() < 0.5:
                gaps = [(a + 1, b) for a, b in zip([_day(data["count_on"]) - 40, *days], days) if a + 1 < b]
                gaps.append((days[-1] + 1 if days else _day(data["count_on"]) - 5, None))
                start, end = rng.choice(gaps)
                if FIRST <= start <= FINAL:
                    batch["held_from"], batch["held_until"] = _text(start), end and _text(end)
            continue
        start = _day(batch["held_from"])
        end = batch["held_until"] and _day(batch["held_until"])
        if not any(start <= day and (end is None or day < end) for day in days) and rng.random() < 0.3:
            batch["held_from"] = batch["held_until"] = None
            continue
        start = _within(start, after, rng)
        if end is not None:
            end = _within(end, after, rng)
        if FIRST <= start <= FINAL and (end is None or start < end <= FINAL):
            batch["held_from"], batch["held_until"] = _text(start), end and _text(end)


def _move_last_days(data, rng):
    count_on = _day(data["count_on"])
    for product in sorted({batch["product"] for batch in data["batches"]}):
        own = [batch for batch in data["batches"] if batch["product"] == product and batch["expires"]]
        needed = [_day(o["date"]) + o["min_days"] for o in _handled(data, product)]
        for last in sorted({_day(batch["expires"]) for batch in own}):
            others = {_day(batch["expires"]) for batch in own} - {last}
            marks = [*needed, count_on, count_on + data["warn_days"], *others, *(day + 1 for day in others)]
            new = _within(last, marks, rng)
            if FIRST <= new <= FINAL:
                for batch in [b for b in own if _day(b["expires"]) == last]:
                    batch["expires"] = _printed(new, rng)


def _move_min_days(data, rng):
    for order in _handled(data):
        day = _day(order["date"])
        lasts = [_day(b["expires"]) + 1 for b in data["batches"] if b["product"] == order["product"] and b["expires"]]
        new = _within(day + order["min_days"], lasts, rng, low=day) - day
        order["min_days"] = min(new, max(order["min_days"], 1000))


def _move_count(data, rng):
    count_on = _day(data["count_on"])
    lasts = [_day(batch["expires"]) + 1 for batch in data["batches"] if batch["expires"]]
    end = _within(count_on + data["warn_days"], lasts, rng, low=count_on)
    if end - count_on <= 1000:
        data["warn_days"] = end - count_on
    end = count_on + data["warn_days"]
    marks = lasts + [_day(o["date"]) + 1 for o in data["orders"]] + [_day(b["received"]) + 1 for b in data["batches"]]
    new = _within(count_on, marks, rng)
    if 0 <= end - new <= 1000 and FIRST <= new <= FINAL:
        data["count_on"], data["warn_days"] = _text(new), end - new


# Kind 3, a shift: all days move by the same number of days, which changes no distance between them. A month is "the final
# day of that month", so it is moved as that day. The answer stays the same.
def days_shifted(data, rng):
    days = [_day(data["count_on"])] + [_day(order["date"]) for order in data["orders"]]
    for batch in data["batches"]:
        days += [_day(batch[key]) for key in ("received", "expires", "held_from", "held_until") if batch[key]]
    by = rng.randint(max(FIRST - min(days), -800), min(FINAL - max(days), 800))
    data["count_on"] = _text(_day(data["count_on"]) + by)
    for order in data["orders"]:
        order["date"] = _text(_day(order["date"]) + by)
    for batch in data["batches"]:
        for key in ("received", "held_from", "held_until"):
            batch[key] = batch[key] and _text(_day(batch[key]) + by)
        batch["expires"] = batch["expires"] and _printed(_day(batch["expires"]) + by, rng)
    return data


# Kind 3, items without effect: orders are handled by date, and on the same date as listed, so taking away the orders handled
# after a certain one has no effect on that one and those before it.
def later_orders_removed(data, rng):
    orders = data["orders"]
    line = sorted((i for i in range(len(orders)) if orders[i]["date"] < data["count_on"]), key=lambda i: orders[i]["date"])
    ends = list(range(1, len(line)))
    if not ends:
        raise Unfit
    row = [(orders[i]["date"], orders[i]["product"]) for i in line]
    inside = [n for n in ends if row[n - 1] in row[n:]]
    kept = set(line[:rng.choice(inside if inside and rng.random() < 0.8 else ends)])
    data["orders"] = [order for i, order in enumerate(orders) if i in kept]
    return data


def _compare_later(data, output, changed, changed_output):
    before = _by_order(data["orders"], output["orders"])
    after = _by_order(changed["orders"], changed_output["orders"])
    if any(before[key] != entry for key, entry in after.items()):
        return "an order depends on orders handled after it"
    return None


def _new_name(taken, stem):
    number = 1
    while f"{stem}-{number}" in taken:
        number += 1
    taken.add(f"{stem}-{number}")
    return f"{stem}-{number}"


def _batch(name, product, received, units, expires, held_from=None, held_until=None):
    return {"id": name, "product": product, "received": _text(received), "units": units, "expires": expires,
            "held_from": held_from and _text(held_from), "held_until": held_until and _text(held_until)}


# Kind 3, batches added that no order can use: they arrive on the day before the count or on the day of the count, are on
# hold on the day of every order of their product, or keep too short for each of them. No order changes. The spec states
# what each does to the stock: it counts if received before count_on; it is expired if its last day is before count_on,
# else on hand, on hold or not, and expiring if its last day is one of the warn_days days from count_on.
def batches_added(data, rng):
    count_on, warn_days = _day(data["count_on"]), data["warn_days"]
    ids = {batch["id"] for batch in data["batches"]}
    products = sorted({batch["product"] for batch in data["batches"]})
    names = {row["product"] for row in data["batches"] + data["orders"]}
    products.append(_new_name(names, "new"))
    lasts = [count_on - 1, count_on, count_on + warn_days - 1, count_on + warn_days, None]
    rows = [(rng.choice(products), count_on - 1, last, None, None) for last in lasts]
    rows.append((rng.choice(products), count_on, count_on + rng.choice([0, warn_days, 50]), None, None))
    rows.append((rng.choice(products), count_on - 1, count_on + rng.randint(0, 50), count_on - rng.randint(0, 1), None))
    for product in products:
        own = _handled(data, product)
        if own:
            days = [_day(order["date"]) for order in own]
            until = rng.choice([None, max(days) + 1])
            rows.append((product, min(days) - 1, rng.choice([None, max(days) + 1000]), min(days), until))
            rows.append((product, min(days) - 1, min(_day(o["date"]) + o["min_days"] for o in own) - 1, None, None))
    rng.shuffle(rows)
    for product, received, last, held_from, held_until in rows[:8]:
        if all(day is None or FIRST <= day <= FINAL for day in (received, last, held_from, held_until)):
            data["batches"].append(_batch(_new_name(ids, "add"), product, received, rng.randint(1, 400),
                                          None if last is None else _printed(last, rng), held_from, held_until))
    return data


def _compare_batches_added(data, output, changed, changed_output):
    if changed_output["orders"] != output["orders"]:
        return "a batch that no order can use changed an order"
    count_on = _day(data["count_on"])
    more = Counter()
    for batch in changed["batches"][len(data["batches"]):]:
        if _day(batch["received"]) >= count_on:
            continue
        ahead = None if batch["expires"] is None else _day(batch["expires"]) - count_on
        more[batch["product"], "expired" if ahead is not None and ahead < 0 else "on_hand"] += batch["units"]
        if ahead is not None and 0 <= ahead < data["warn_days"]:
            more[batch["product"], "expiring"] += batch["units"]
    before = {row["product"]: row for row in output["stock"]}
    for row in changed_output["stock"]:
        old = before.get(row["product"], Counter())
        if any(row[key] - old[key] != more[row["product"], key] for key in ("on_hand", "expiring", "expired")):
            return "batches added did not change the stock as they must"
    return None


# Kind 3, orders added that must have no effect on anything else: one for more units than all batches of its product ever
# had is turned down ([]) and "takes nothing from stock"; one dated count_on or later is not handled (null).
def orders_added(data, rng):
    count_on = _day(data["count_on"])
    total = Counter()
    for batch in data["batches"]:
        total[batch["product"]] += batch["units"]
    days = [_day(order["date"]) for order in _handled(data)] or [count_on - 1]
    names = {row["product"] for row in data["batches"] + data["orders"]}
    for product in [*sorted(total), _new_name(names, "new")]:
        if total[product] < 10_000:
            data["orders"].append({"product": product, "date": _text(rng.choice(days)),
                                   "units": total[product] + 1, "min_days": 0})
        data["orders"].append({"product": product, "date": _text(min(FINAL, count_on + rng.choice([0, 0, 1, 9]))),
                               "units": rng.randint(1, 5), "min_days": 0})
    return data


def _compare_orders_added(data, output, changed, changed_output):
    size = len(data["orders"])
    if changed_output["orders"][:size] != output["orders"] or changed_output["stock"] != output["stock"]:
        return "an order that takes nothing changed something else"
    for order, entry in zip(changed["orders"][size:], changed_output["orders"][size:]):
        if entry != (None if order["date"] >= data["count_on"] else []):
            return "an order added is not turned down or not left out as it must be"
    return None


# Kind 3, batches and orders added whose effect the spec states directly. For some products, orders are added on a day after
# all their handled orders, with batches that can't be used before that. So no other order changes. The last day of the
# batches called first, split, least and equal is exactly min_days after the day of the added order, and no batch there
# before has that last day. So they come before all of those in the sequence. The rule for each is given below.
def last_orders_added(data, rng):
    count_on = _day(data["count_on"])
    ids = {batch["id"] for batch in data["batches"]}
    names = {row["product"] for row in data["batches"] + data["orders"]}
    room = {product: max([_day(o["date"]) for o in _handled(data, product)], default=count_on - 3) + 1
            for product in sorted(names)}
    products = [product for product in room if room[product] < count_on]
    rng.shuffle(products)
    for add in rng.sample([_add_first, _add_whole, _add_split, _add_least, _add_equal], 4):
        product = products.pop() if products else _new_name(names, "new")
        day = rng.choice([count_on - 1, rng.randint(room.get(product, count_on - 3), count_on - 1)])
        if day - 1 < FIRST:
            raise Unfit
        own = [batch for batch in data["batches"] if batch["product"] == product]
        taken = {_day(batch["expires"]) for batch in own if batch["expires"]}
        month_end = _day(_text(day)[:7])
        choices = [0, 1, count_on - day, count_on - day + data["warn_days"], month_end - day, month_end - day,
                   rng.randint(0, 60), rng.randint(0, 400)]
        choices = [n for n in choices if n <= 1000 and day + n < FINAL and day + n not in taken]
        if not choices:
            raise Unfit
        early = max(FIRST, room.get(product, count_on - 3) - 1)  # arriving then is too late for the orders handled before
        add(data, rng, ids, product, day, rng.choice(choices), max([batch["units"] for batch in own], default=0), early)
    return data


def _ask(data, product, day, units, min_days):
    data["orders"].append({"product": product, "date": _text(day), "units": units, "min_days": min_days})


# "If several do [have enough], the first of them in the sequence is used": the batch called first, usable from this day on.
def _add_first(data, rng, ids, product, day, min_days, most, early):
    last, units = day + min_days, rng.randint(1, 40)
    held = rng.choice([(None, None), (day - 1, day), (day + 1, None)])
    rows = [_batch(_new_name(ids, "first"), product, day - 1, units + rng.choice([0, 7, 60]), _printed(last, rng), *held),
            _batch(_new_name(ids, "add"), product, day - 1, units, rng.choice([None, _printed(last + 1, rng)])),
            rng.choice([_batch(_new_name(ids, "add"), product, day, units, _printed(last, rng)),
                        _batch(_new_name(ids, "add"), product, day - 1, units, _printed(last, rng), day, None),
                        _batch(_new_name(ids, "add"), product, day - 1, units, _printed(last - 1, rng))])]
    rng.shuffle(rows)
    data["batches"] += rows
    _ask(data, product, day, units, min_days)


# "To avoid splitting an order, it is taken from a single batch if one of them has enough units left": the batch called whole
# has enough, a smaller one that keeps less long does not.
def _add_whole(data, rng, ids, product, day, min_days, most, early):
    small = rng.randint(1, 30)
    units = small + rng.randint(1, 30)
    rows = [_batch(_new_name(ids, "add"), product, day - 1, small, _printed(day + min_days, rng)),
            _batch(_new_name(ids, "whole"), product, day - 1, units + rng.choice([0, 0, 9]), None)]
    rng.shuffle(rows)
    data["batches"] += rows
    _ask(data, product, day, units, min_days)


# "If none does, the order is taken from the batches in sequence, using up each one": the order is for more than any batch
# has, and for what the two added batches have together.
def _add_split(data, rng, ids, product, day, min_days, most, early):
    small = rng.randint(1, 30)
    large = most + rng.randint(1, 30)
    if small + large > 10_000:
        raise Unfit
    data["batches"] += [_batch(_new_name(ids, "add"), product, day - 1, large, None),
                        _batch(_new_name(ids, "split"), product, day - 1, small, _printed(day + min_days, rng))]
    _ask(data, product, day, small + large, min_days)


# "The one with the fewest units left at that moment comes first": the first order fits into one of the two batches only and
# leaves it with fewer units than the other. The second order fits into both.
def _add_least(data, rng, ids, product, day, min_days, most, early):
    rest, other = rng.randint(1, 10), rng.randint(11, 30)
    first = other + rng.randint(1, 20)
    rows = [_batch(_new_name(ids, "add"), product, day - 1, other, _printed(day + min_days, rng)),
            _batch(_new_name(ids, "least"), product, day - 1, first + rest, _printed(day + min_days, rng))]
    rng.shuffle(rows)
    data["batches"] += rows
    _ask(data, product, day, first, min_days)
    _ask(data, product, day, rng.randint(1, rest), min_days)


# "If that is equal too, the one listed first in batches".
def _add_equal(data, rng, ids, product, day, min_days, most, early):
    units = rng.randint(1, 30)
    later = _new_name(ids, "add")
    data["batches"] += [_batch(_new_name(ids, "equal"), product, day - 1, units, _printed(day + min_days, rng)),
                        _batch(later, product, max(early, day - 3), units, _printed(day + min_days, rng))]
    _ask(data, product, day, rng.randint(1, units), min_days)


def _compare_last(data, output, changed, changed_output):
    size = len(data["orders"])
    if changed_output["orders"][:size] != output["orders"]:
        return "orders added at the end changed an order handled before"
    entries = defaultdict(list)
    for order, entry in zip(changed["orders"][size:], changed_output["orders"][size:]):
        entries[order["product"]].append((order["units"], entry))
    for batch in changed["batches"][len(data["batches"]):]:
        kind = batch["id"].split("-")[0]
        for units, entry in entries[batch["product"]]:
            if kind in ("first", "least", "equal") and entry != [{"id": batch["id"], "units": units}]:
                return f"an order added is not taken from the batch that comes first ({kind})"
            if kind == "whole" and len(entry or []) != 1:
                return "an order added is split or turned down although one batch has enough"
            if kind == "split" and (not entry or entry[0] != {"id": batch["id"], "units": batch["units"]}):
                return "an order added does not begin by using up the batch that comes first"
    return None


COMPARE = {
    "rearranged": _compare_rearranged,
    "days_moved": _same,
    "days_shifted": _same,
    "later_orders_removed": _compare_later,
    "batches_added": _compare_batches_added,
    "orders_added": _compare_orders_added,
    "last_orders_added": _compare_last,
}

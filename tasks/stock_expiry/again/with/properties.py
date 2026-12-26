"""What must hold for every right answer. Kinds: 1 a fact about the output, 2 a total that is conserved, 3 the effect of a change."""
from calendar import monthrange
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date

FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
NEVER = 10**9
SIGNS = "-0123456789abcdefghijklmnopqrstuvwxyz"
OTHER_NAME = str.maketrans(SIGNS, SIGNS[::-1])


def _day(text):
    return date.fromisoformat(text).toordinal()


def _text(day):
    return str(date.fromordinal(day))


def _last(batch):
    text = batch["expires"]
    if text is None:
        return NEVER
    return _day(text if len(text) == 10 else f"{text}-{monthrange(int(text[:4]), int(text[5:]))[1]}")


def _handled(data, product):
    """Places of the product's orders dated before the count, by date and then as listed."""
    places = [i for i, order in enumerate(data["orders"])
              if order["product"] == product and order["date"] < data["count_on"]]
    return sorted(places, key=lambda i: data["orders"][i]["date"])


def _products(data):
    return sorted({batch["product"] for batch in data["batches"]})


def _whole(value):
    return type(value) is int and value >= 0


# ---- check ----

def check(data, output):
    return _shape(data, output) or _entries(data, output) or _splits(data, output) or _totals(data, output)


def _shape(data, output):
    # Kind 1. Output: the keys, one entry per order, whole numbers.
    if type(output) is not dict or set(output) != {"orders", "stock"}:
        return "the output does not have exactly the keys orders and stock"
    if type(output["orders"]) is not list or len(output["orders"]) != len(data["orders"]):
        return "orders is not a list with one entry per order"
    for entry in output["orders"]:
        if entry is None:
            continue
        if type(entry) is not list:
            return "an entry of orders is neither a list nor null"
        for part in entry:
            if type(part) is not dict or set(part) != {"id", "units"} or type(part["id"]) is not str:
                return "a part of an order does not have the right form"
            if not _whole(part["units"]) or part["units"] == 0:
                return "the units taken from a batch are not a whole number above 0"
    if type(output["stock"]) is not list:
        return "stock is not a list"
    for row in output["stock"]:
        if type(row) is not dict or set(row) != {"product", "on_hand", "expiring", "expired"}:
            return "a row of stock does not have the right keys"
        if not all(_whole(row[key]) for key in ("on_hand", "expiring", "expired")):
            return "a number in stock is not a whole number from 0"
        # Kind 1. Output: expiring units are also part of on_hand.
        if row["expiring"] > row["on_hand"]:
            return "more units are expiring than on hand"
    # Kind 1. Output: one row for every product in batches, in ascending order.
    if [row["product"] for row in output["stock"]] != _products(data):
        return "stock does not list the products of the batches in ascending order"
    return None


def _entries(data, output):
    batches = {batch["id"]: batch for batch in data["batches"]}
    for order, entry in zip(data["orders"], output["orders"]):
        if entry is None:
            continue
        # Kind 1. Stock count: orders dated count_on or later are not handled.
        if order["date"] >= data["count_on"]:
            return "an order of the day of the count or later was handled"
        ids = [part["id"] for part in entry]
        # Kind 1. Output: an entry lists batches of the input, each once.
        if len(set(ids)) < len(ids) or not set(ids) <= set(batches):
            return "an order names a batch twice, or one that does not exist"
        # Kind 2. Orders: an order is taken in full or not at all.
        if entry and sum(part["units"] for part in entry) != order["units"]:
            return "the units taken do not add up to the order"
        day = _day(order["date"])
        for batch in map(batches.get, ids):
            # Kind 1. Orders: a batch that is used is of the product ordered.
            if batch["product"] != order["product"]:
                return "an order was taken from a batch of another product"
            # Kind 1 (bound). Batches: used from the day after it was received on.
            if batch["received"] >= order["date"]:
                return "a batch was used before the day after its arrival"
            # Kind 1 (bound). Orders: the last day is at least min_days days after the order.
            if _last(batch) < day + order["min_days"]:
                return "a batch was used that does not keep long enough"
            # Kind 1 (bound). Batches: not used from held_from until held_until.
            if batch["held_from"] and batch["held_from"] <= order["date"] and (
                    batch["held_until"] is None or order["date"] < batch["held_until"]):
                return "a batch was used while it was on hold"
    return None


def _splits(data, output):
    batches = {batch["id"]: (place, batch) for place, batch in enumerate(data["batches"])}
    for product in {order["product"] for order in data["orders"]}:
        taken, finished = Counter(), set()
        for i in _handled(data, product):
            entry = output["orders"][i] or []
            if len(entry) > 1:
                left = [batches[part["id"]][1]["units"] - taken[part["id"]] for part in entry]
                # Kind 1 (bound). Orders: an order is only split if no single batch has enough.
                if max(left) >= data["orders"][i]["units"]:
                    return "an order was split although one of its batches had enough units"
                # Kind 1 (order). Orders: batches are used by last day, then fewest units left, then as listed.
                ranks = [(_last(batches[part["id"]][1]), units, batches[part["id"]][0])
                         for part, units in zip(entry, left)]
                if ranks != sorted(ranks):
                    return "the batches of a split order are not in sequence"
            for part in entry:
                taken[part["id"]] += part["units"]
            finished.update(part["id"] for part in entry[:-1])
        # Kind 2. Batches and orders: no more is taken from a batch than arrived.
        if any(units > batches[name][1]["units"] for name, units in taken.items()):
            return "more units were taken from a batch than it had"
        # Kind 2. Orders: a batch is used up before a split order goes on to the next one.
        if any(taken[name] != batches[name][1]["units"] for name in finished):
            return "a split order went on to the next batch before using one up"
    return None


def _totals(data, output):
    # Kind 2. Stock count: the units that arrived before the count are taken by orders, on hand or expired.
    total = Counter()
    product_of = {batch["id"]: batch["product"] for batch in data["batches"]}
    for batch in data["batches"]:
        if batch["received"] < data["count_on"]:
            total[batch["product"]] += batch["units"]
    for entry in output["orders"]:
        for part in entry or []:
            total[product_of[part["id"]]] -= part["units"]
    for row in output["stock"]:
        if row["on_hand"] + row["expired"] != total[row["product"]]:
            return "the units taken, on hand and expired do not add up to the units that arrived"
    return None


# ---- changes ----

def changes(data, rng):
    made = [("same_answer", _same_answer(data, rng)), ("additions", _additions(data, rng)),
            ("one_day_batches", _one_day_batches(data, rng)), ("earlier_order_or_day", _earlier(data, rng))]
    return [(name, changed) for name, changed in made if changed is not None]


def compare(name, data, output, changed, changed_output):
    return {"same_answer": _compare_same, "additions": _compare_additions, "one_day_batches": _compare_one_day,
            "earlier_order_or_day": _compare_earlier}[name](data, output, changed, changed_output)


def _new_id(used, stem):
    number = 1
    while f"{stem}{number}" in used:
        number += 1
    used.add(f"{stem}{number}")
    return f"{stem}{number}"


def _batch(name, product, received, units, last, held_from=None):
    return {"id": name, "product": product, "received": _text(received), "units": units,
            "expires": None if last is None else _text(last),
            "held_from": None if held_from is None else _text(held_from), "held_until": None}


def _order(product, day, units, min_days=0):
    return {"product": product, "date": _text(day), "units": units, "min_days": min_days}


# -- same_answer

def _relisted(keys):
    """The places in reverse, but places with the same key keep their order."""
    groups = defaultdict(list)
    for place, key in enumerate(keys):
        groups[key].append(place)
    turns = {key: iter(places) for key, places in groups.items()}
    return [next(turns[key]) for key in reversed(keys)]


def _order_places(data):
    return _relisted([(order["product"], order["date"]) for order in data["orders"]])


def _same_answer(data, rng):
    new = deepcopy(data)
    count = _day(data["count_on"])
    for product in {order["product"] for order in data["orders"]}:
        _part_same_dates(new, product, count)
    for order in new["orders"]:
        # Kind 3. Stock count: orders dated count_on or later are not handled, whatever their day.
        if order["date"] >= data["count_on"]:
            day = _day(order["date"])
            order["date"] = _text(count if day > count else min(LAST, day + rng.randint(1, 9)))
    for product in _products(data):
        own = [batch for batch in new["batches"] if batch["product"] == product]
        orders = [new["orders"][i] for i in _handled(new, product)]
        days = sorted({_day(order["date"]) for order in orders})
        for batch in own:
            _move_received(batch, [*days, count], rng)
            _move_hold(batch, days, rng)
        needed = {_day(order["date"]) + order["min_days"] for order in orders}
        _move_last_days(own, needed | {count, count + data["warn_days"]}, rng)
    _move_warning(new, count)
    # Kind 3. Input: batches and orders are in no particular order; only equal last days and equal dates go by the list.
    new["batches"] = [new["batches"][i] for i in _relisted([(b["product"], _last(b)) for b in new["batches"]])]
    new["orders"] = [new["orders"][i] for i in _order_places(data)]
    # Kind 3. Input: ids and products are only names.
    for batch in new["batches"]:
        batch["id"] = batch["id"].translate(OTHER_NAME)
    for item in new["batches"] + new["orders"]:
        item["product"] = item["product"].translate(OTHER_NAME)
    return new


def _part_same_dates(new, product, count):
    # Kind 3. Orders: those of one date are handled as listed, so the later ones may as well be dated a day later
    # (or the earlier ones a day earlier) if no date of a batch or other order lies between. min_days makes up for the day.
    own = [batch for batch in new["batches"] if batch["product"] == product]
    by_day = defaultdict(list)
    for i in _handled(new, product):
        by_day[_day(new["orders"][i]["date"])].append(new["orders"][i])
    for day, orders in sorted(by_day.items()):
        if len(orders) < 2:
            continue
        for step, moved in ((1, orders[1:]), (-1, orders[:1])):
            to, low = day + step, min(day, day + step)
            if (to in by_day or not FIRST <= to < count
                    or any(not 0 <= order["min_days"] - step <= 1000 for order in moved)
                    or any(_day(batch["received"]) == low for batch in own)
                    or any(batch[key] and _day(batch[key]) == low + 1
                           for batch in own for key in ("held_from", "held_until"))):
                continue
            for order in moved:
                order["date"] = _text(to)
                order["min_days"] -= step
            by_day = {**by_day, to: moved}
            break


def _other_end(value, low, high):
    """The end of low..high that is further from value."""
    return low if value - low > high - value else high


def _move_received(batch, days, rng):
    # Kind 3. Batches: a batch is there from the next day on, so only the order days and the count it precedes matter.
    day = _day(batch["received"])
    low = max([d for d in days if d <= day], default=max(FIRST, day - rng.randint(0, 9)))
    high = min([d - 1 for d in days if d > day], default=min(LAST, day + rng.randint(0, 9)))
    batch["received"] = _text(_other_end(day, low, high))


def _move_hold(batch, days, rng):
    # Kind 3. Batches and stock count: a hold only matters on the days of orders; units on hold stay on hand.
    if batch["held_from"] is None:
        first = max(days, default=_day(batch["received"])) + 1
        if rng.random() < 0.5 and first <= LAST:
            batch["held_from"] = _text(first)
        return
    start = _day(batch["held_from"])
    end = _day(batch["held_until"]) if batch["held_until"] else None
    if not any(start <= d and (end is None or d < end) for d in days) and rng.random() < 0.4:
        batch["held_from"] = batch["held_until"] = None
        return
    if end is None:
        after = max([start, *days]) + 1
        if after <= LAST and rng.random() < 0.5:
            batch["held_until"] = _text(after)
    else:
        low = max([start, *(d for d in days if d < end)]) + 1
        high = min([d for d in days if d >= end], default=min(LAST, end + rng.randint(0, 9)))
        end = _other_end(end, low, high)
        batch["held_until"] = _text(end)
    low = max([d + 1 for d in days if d < start], default=max(FIRST, start - rng.randint(0, 9)))
    high = min([d for d in days if d >= start], default=start)
    if end is not None:
        high = min(high, end - 1)
    batch["held_from"] = _text(_other_end(start, low, high))


def _move_last_days(own, limits, rng):
    # Kind 3. Batches: a printed month means its final day.
    # Kind 3. Orders and stock count: last days only matter by their sequence, by the days up to which orders need the
    # goods, and by the count and the warning period. Batches with the same last day move together.
    for last in sorted({_last(batch) for batch in own}):
        group = [batch for batch in own if _last(batch) == last]
        others = {_last(batch) for batch in own} - {last}
        if last == NEVER:
            if max([*limits, *others], default=0) < LAST and rng.random() < 0.5:
                for batch in group:
                    batch["expires"] = _text(LAST)
            continue
        low = max([d for d in limits if d <= last] + [d + 1 for d in others if d < last],
                  default=max(FIRST, last - rng.randint(0, 40)))
        high = min([d - 1 for d in limits | others if d > last and d != NEVER],
                   default=min(LAST, last + rng.randint(0, 40)))
        to = _other_end(last, max(low, FIRST), min(high, LAST)) if rng.random() < 0.7 else last
        for batch in group:
            batch["expires"] = _text(to)


def _move_warning(new, count):
    # Kind 3. Stock count: warn_days only matters by the last days inside the period.
    end = count + new["warn_days"]
    lasts = {_last(batch) for batch in new["batches"]}
    low = max([d + 1 for d in lasts if count <= d < end], default=count)
    high = min([d for d in lasts if d >= end] + [count + 1000, end + 30])
    new["warn_days"] = _other_end(end, low, high) - count


def _compare_same(data, output, changed, changed_output):
    def renamed(entry):
        return entry and [{**part, "id": part["id"].translate(OTHER_NAME)} for part in entry]

    if [renamed(output["orders"][i]) for i in _order_places(data)] != changed_output["orders"]:
        return "an order changed, though only names, the listing and days that don't matter did"
    rows = {row["product"]: row for row in changed_output["stock"]}
    for row in output["stock"]:
        name = row["product"].translate(OTHER_NAME)
        if rows.get(name) != {**row, "product": name}:
            return "the stock changed, though only names, the listing and days that don't matter did"
    return None


# -- additions

def _additions(data, rng):
    count = _day(data["count_on"])
    products = _products(data)
    if len(data["batches"]) > 90 or len(data["orders"]) > 95 or not FIRST + 2 <= count <= LAST - 1001:
        return None
    new = deepcopy(data)
    used = {batch["id"] for batch in data["batches"]}
    names = {item["product"] for item in data["batches"] + data["orders"]}
    product = rng.choice(products) if products else _new_id(names, "n")

    # Kind 3. Batches and stock count: a batch received on or after the last order day is used by no order; its units are
    # all in the count, by its last day, and not at all if it is received on count_on.
    received = max([_day(data["orders"][i]["date"]) for i in _handled(data, product)], default=count - 1)
    end = count + data["warn_days"]
    late = [("expired-", count - 1), ("later-", end), ("later-", None)]
    if data["warn_days"]:
        late += [("soon-", count), ("soon-", end - 1)]
    for i, (stem, last) in enumerate(late):
        held_from = received if rng.random() < 0.4 else None
        new["batches"].append(_batch(_new_id(used, stem), product, received, 4**i, last, held_from))
    new["batches"].append(_batch(_new_id(used, "absent-"), product, count, 5000, None))

    # Kind 3. Orders: an order for exactly what all its batches hold uses them all up, the earliest last day first.
    pair, day, keep = _new_id(names, rng.choice(["a", "m-", "z"])), count - 1, rng.randint(0, 9)
    small, big = rng.randint(1, 5), rng.randint(6, 9)
    new["batches"].append(_batch(_new_id(used, "second-"), pair, day - 1, small, day + keep + 1))
    new["batches"].append(_batch(_new_id(used, "first-"), pair, day - 1, big, day + keep))
    new["orders"].append(_order(pair, day, small + big, keep))
    # Kind 3. Stock count: an order dated count_on is not handled.
    new["orders"].append(_order(product, count, 1))
    # Kind 3. Orders: an order for more than all batches hold is turned down and takes nothing. Without batches too.
    new["orders"].append(_order(_new_id(names, "none-"), day, 1))
    total = sum(batch["units"] for batch in new["batches"]
                if batch["product"] == product and batch["received"] < data["count_on"])
    if total < 10_000:
        new["orders"].append(_order(product, received, total + 1))
    return new


def _compare_additions(data, output, changed, changed_output):
    size = len(data["orders"])
    if changed_output["orders"][:size] != output["orders"]:
        return "an order changed because of batches and orders that can't affect it"
    second, first = changed["batches"][-2:]
    entries = changed_output["orders"][size:]
    if entries[0] != [{"id": batch["id"], "units": batch["units"]} for batch in (first, second)]:
        return "an added order for all units of two added batches did not use them up in sequence"
    if entries[1] is not None:
        return "an added order of the day of the count was handled"
    if any(entry != [] for entry in entries[2:]):
        return "an added order that is too large was not turned down"
    more = defaultdict(Counter)
    for batch in changed["batches"][len(data["batches"]):-2]:
        effect = batch["id"].split("-")[0]
        for key in {"expired": ["expired"], "later": ["on_hand"], "soon": ["on_hand", "expiring"], "absent": []}[effect]:
            more[batch["product"]][key] += batch["units"]
    before = {row["product"]: row for row in output["stock"]}
    for row in changed_output["stock"]:
        old = before.get(row["product"], {})
        for key in ("on_hand", "expiring", "expired"):
            if row[key] != old.get(key, 0) + more[row["product"]][key]:
                return f"{key} did not change by the units of the added batches"
    return None


# -- one_day_batches

def _one_day_batches(data, rng):
    # Kind 3. Orders: a batch is added that only one order can use, because it arrives the day before and is on hold from
    # the day after. It comes either last in the sequence and has enough for the order, or first and has one unit.
    new = deepcopy(data)
    used = {batch["id"] for batch in data["batches"]}
    for product in _products(data):
        lasts = {_last(batch) for batch in data["batches"] if batch["product"] == product}
        orders = [data["orders"][i] for i in _handled(data, product)]
        dates = Counter(order["date"] for order in orders)
        at_end = NEVER not in lasts and rng.random() < 0.6
        for order in orders:
            day = _day(order["date"])
            if dates[order["date"]] > 1 or day == FIRST or len(new["batches"]) >= 100:
                continue
            if at_end:
                units, last = rng.choice([order["units"], order["units"], 10_000]), None
            else:
                units, last = 1, day + order["min_days"]
                if order["units"] == 1 or last in lasts or last > LAST:
                    continue
            new["batches"].append(_batch(_new_id(used, "day-"), product, day - 1, units, last, day + 1 if day < LAST else None))
    return new if len(new["batches"]) > len(data["batches"]) else None


def _compare_one_day(data, output, changed, changed_output):
    added = {(batch["product"], _day(batch["received"]) + 1): batch for batch in changed["batches"][len(data["batches"]):]}
    for product in _products(data):
        for i in _handled(data, product):
            order, old, new = data["orders"][i], output["orders"][i], changed_output["orders"][i]
            batch = added.get((product, _day(order["date"])))
            if batch is None or len(old) == 1:
                # Orders: the first single batch with enough stays the first one.
                if new != old:
                    return "an order changed, though the added batch comes later or is too small"
            elif batch["expires"] is None:
                # Orders: the added batch is the only one with enough for all of it.
                if new != [{"id": batch["id"], "units": order["units"]}]:
                    return "an order was not taken from the only batch with enough units"
                if old:
                    break
            elif old:
                # Orders: the added batch is used up first, so the final batch gives one unit less.
                rest = [*old[:-1], {**old[-1], "units": old[-1]["units"] - 1}]
                if new != [{"id": batch["id"], "units": 1}, *(part for part in rest if part["units"])]:
                    return "a split order did not start with the added batch and go on as before"
                break
            elif new:
                break
    return None


# -- earlier_order_or_day

def _earlier(data, rng):
    new = deepcopy(data)
    for product in _products(data):
        first, second = rng.sample([_add_earlier_order, _set_earlier_day], 2)
        first(data, new, product, rng) or second(data, new, product, rng)
    return new if new != data else None


def _groups(data, product):
    groups = defaultdict(list)
    for place, batch in enumerate(data["batches"]):
        if batch["product"] == product:
            groups[_last(batch)].append(place)
    return groups


def _add_earlier_order(data, new, product, rng):
    # Kind 3. Orders: one batch gets more units and arrives before all others, and a new first order takes just those units
    # while no other batch is there. After it the batch has as many units left as before, and only those count.
    if len(new["orders"]) >= 100:
        return False
    handled = _handled(data, product)
    until = data["orders"][handled[0]]["date"] if handled else data["count_on"]
    groups = _groups(data, product)
    fit = [i for group in groups.values() for i in group if data["batches"][i]["received"] < until]
    if not fit:
        return False
    tied = [i for i in fit if len(groups[_last(data["batches"][i])]) > 1]
    place = min(rng.sample(tied, min(2, len(tied))) or [rng.choice(fit)], key=lambda i: data["batches"][i]["units"])
    batch = new["batches"][place]
    days = [_day(b["received"]) for b in data["batches"] if b["product"] == product]
    days += [_day(order["date"]) for order in data["orders"] if order["product"] == product]
    days += [_day(batch["held_from"])] if batch["held_from"] else []
    arrival = min(days) - 2
    top = max(data["batches"][i]["units"] for i in groups[_last(batch)])
    extra = top - batch["units"] + rng.randint(1, 5)
    if arrival < FIRST or _last(batch) < arrival + 1 or batch["units"] + extra > 10_000:
        return False
    batch["received"] = _text(arrival)
    batch["units"] += extra
    new["orders"].append(_order(product, arrival + 1, extra))
    return True


def _set_earlier_day(data, new, product, rng):
    # Kind 3. Orders: among batches with the same last day the one with the fewest units left, then the one listed first,
    # comes first. That batch gets a last day just before the others, which leaves it first until another of them is used.
    needed = {_day(data["orders"][i]["date"]) + data["orders"][i]["min_days"] for i in _handled(data, product)}
    groups, found = _groups(data, product), False
    for last, places in groups.items():
        if len(places) < 2:
            continue
        to = LAST if last == NEVER else last - 1
        if to in groups or to < FIRST or (max(needed, default=0) > LAST if last == NEVER else last in needed):
            continue
        place = min(places, key=lambda i: (data["batches"][i]["units"], i))
        new["batches"][place]["expires"] = _text(to)
        found = True
    return found


def _compare_earlier(data, output, changed, changed_output):
    size = len(data["orders"])
    added = {order["product"]: entry for order, entry in zip(changed["orders"][size:], changed_output["orders"][size:])}
    amounts = {order["product"]: order["units"] for order in changed["orders"][size:]}
    after = {row["product"]: row for row in changed_output["stock"]}
    for row in output["stock"]:
        product = row["product"]
        places = _handled(data, product)
        if product in added:
            batch = next(new for old, new in zip(data["batches"], changed["batches"])
                         if new["product"] == product and new["units"] != old["units"])
            if added[product] != [{"id": batch["id"], "units": amounts[product]}]:
                return "an added first order was not taken from the only batch there"
            if any(output["orders"][i] != changed_output["orders"][i] for i in places):
                return "an order changed, though every batch has the same units left as before"
            if after[product] != row:
                return "the stock changed, though every batch has the same units left as before"
            continue
        moved = {old["id"]: _last(old) for old, new in zip(data["batches"], changed["batches"])
                 if old["product"] == product and old["expires"] != new["expires"]}
        tied = {batch["id"] for batch in data["batches"]
                if batch["product"] == product and _last(batch) in moved.values()} - set(moved)
        for i in places:
            if output["orders"][i] != changed_output["orders"][i]:
                return "an order changed, though the batch that came first among equal last days still does"
            if any(part["id"] in tied for part in output["orders"][i] or []):
                break
    return None

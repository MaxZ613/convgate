"""Properties of a right answer. The kinds are those of the brief: 1 facts, 2 conserved totals, 3 known effects of a change."""
import json
from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date

FIRST, FINAL = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
NEVER = 10**9
COUNTS = ("on_hand", "expiring", "expired")


class OutOfRange(Exception):
    """A changed input would need a day outside 2000 to 2099."""


def _day(text):
    return date.fromisoformat(text).toordinal()


def _text(day):
    if not FIRST <= day <= FINAL:
        raise OutOfRange
    return str(date.fromordinal(day))


def _last_day(text):
    if text is None:
        return NEVER
    if len(text) == 7:
        return _day(f"{text}-{monthrange(int(text[:4]), int(text[5:]))[1]}")
    return _day(text)


def _handled_before(data, a, b):
    """Whether order `a` comes before order `b`. Rule: by date, then as listed."""
    return (data["orders"][a]["date"], a) < (data["orders"][b]["date"], b)


# ---------------------------------------------------------------- one output


def check(data, output):
    return _shape(data, output) or _orders(data, output) or _totals(data, output)


def _shape(data, output):
    # Kind 1. Rule: the output has exactly the keys shown, one entry per order, and whole numbers.
    if type(output) is not dict or set(output) != {"orders", "stock"}:
        return "the output does not have exactly the keys orders and stock"
    if type(output["orders"]) is not list or len(output["orders"]) != len(data["orders"]):
        return "orders is not a list with one entry per order"
    for entry in output["orders"]:
        if entry is None:
            continue
        if type(entry) is not list:
            return "an entry is neither a list nor null"
        for part in entry:
            if type(part) is not dict or set(part) != {"id", "units"} or type(part["id"]) is not str:
                return "a part of an entry does not have the keys id and units"
            if type(part["units"]) is not int or part["units"] < 1:
                return "the units taken from a batch are not a whole number above 0"
    if type(output["stock"]) is not list:
        return "stock is not a list"
    for row in output["stock"]:
        if type(row) is not dict or set(row) != {"product", *COUNTS}:
            return "a row of stock does not have exactly the four keys"
        if any(type(row[key]) is not int or row[key] < 0 for key in COUNTS):
            return "a number in stock is not a whole number from 0"
        # Kind 1. Rule: `expiring` units are also part of `on_hand`.
        if row["expiring"] > row["on_hand"]:
            return "more units are expiring than on hand"
    # Kind 1. Rule: one entry for every product that occurs in `batches`, in ascending order.
    if [row["product"] for row in output["stock"]] != sorted({batch["product"] for batch in data["batches"]}):
        return "stock does not list the products of the batches in ascending order"
    return None


def _orders(data, output):
    batches = {batch["id"]: batch for batch in data["batches"]}
    for order, entry in zip(data["orders"], output["orders"]):
        if not entry:
            continue
        ids = [part["id"] for part in entry]
        # Kind 1. Rule: an entry lists batches, each with the units taken from it.
        if len(set(ids)) < len(ids) or not set(ids) <= set(batches):
            return "an entry names a batch twice or one that does not exist"
        # Kind 2. Rule: an order is taken whole or turned down.
        if sum(part["units"] for part in entry) != order["units"]:
            return "the units taken for an order are not the units ordered"
        used, day = [batches[name] for name in ids], _day(order["date"])
        for batch in used:
            # Kind 1. Rule: an order uses batches of its product.
            if batch["product"] != order["product"]:
                return "an order is taken from another product"
            # Kind 1, a bound. Rule: a batch can be used from the day after it is received.
            if _day(batch["received"]) >= day:
                return "an order is taken from a batch that had not arrived the day before"
            # Kind 1, a bound. Rule: the last day is at least `min_days` days after the order.
            if _last_day(batch["expires"]) < day + order["min_days"]:
                return "an order is taken from a batch that does not keep long enough"
            # Kind 1, a bound. Rule: a batch on hold on the day of the order can't be used.
            if batch["held_from"] and batch["held_from"] <= order["date"] \
                    and (batch["held_until"] is None or order["date"] < batch["held_until"]):
                return "an order is taken from a batch on hold"
        # Kind 1, order. Rule: batches are used in sequence by their last day.
        lasts = [_last_day(batch["expires"]) for batch in used]
        if lasts != sorted(lasts):
            return "the batches of an order are not in the sequence of their last days"
    return None


def _taken(output):
    taken = Counter()
    for entry in output["orders"]:
        for part in entry or []:
            taken[part["id"]] += part["units"]
    return taken


def _left(data, output, number, name):
    """Units in a batch before an order: those it arrived with, less those the output takes from it earlier."""
    units = next(batch["units"] for batch in data["batches"] if batch["id"] == name)
    return units - sum(part["units"] for i, entry in enumerate(output["orders"]) for part in entry or []
                       if part["id"] == name and _handled_before(data, i, number))


def _totals(data, output):
    taken = _taken(output)
    units = {batch["id"]: batch["units"] for batch in data["batches"]}
    # Kind 2. Rule: a batch has `units` units on arrival.
    if any(taken[name] > units[name] for name in taken):
        return "more units are taken from a batch than it had"
    for number, entry in enumerate(output["orders"]):
        if entry and len(entry) > 1:
            # Kind 2. Rule: each batch is used up before going on to the next.
            if any(taken[part["id"]] != units[part["id"]] for part in entry[:-1]):
                return "an order goes on to the next batch before one is used up"
            # Kind 1, a bound. Rule: an order is taken from a single batch if one has enough units left.
            if any(_left(data, output, number, part["id"]) >= data["orders"][number]["units"] for part in entry):
                return "an order is split although one of its batches had enough"
    # Kind 2. Rule: the count covers all units left in the batches received before `count_on`.
    arrived = Counter()
    for batch in data["batches"]:
        if batch["received"] < data["count_on"]:
            arrived[batch["product"]] += batch["units"] - taken[batch["id"]]
    for row in output["stock"]:
        if row["on_hand"] + row["expired"] != arrived[row["product"]]:
            return "the units received are not the units taken, on hand and expired"
    return None


# ---------------------------------------------------------------- changed inputs


def changes(data, rng):
    made = []
    for name, change in (("extras", _extras), ("newcomers", _newcomers), ("restated", _restated)):
        try:
            result = change(data, rng)
        except OutOfRange:
            continue
        if result:
            notes, changed = result
            if len(changed["batches"]) <= 100 and len(changed["orders"]) <= 100:
                made.append((f"{name} {json.dumps(notes)}", changed))
    return made


def compare(name, data, output, changed, changed_output):
    kind, notes = name.split(" ", 1)
    judge = {"extras": _compare_extras, "newcomers": _compare_newcomers, "restated": _compare_restated}[kind]
    return judge(json.loads(notes), data, output, changed, changed_output)


def _fresh(taken, stem):
    return next(name for n in range(1000) if (name := f"{stem}{n}") not in taken)


def _batch(name, product, received, units, last, hold=(None, None)):
    return {"id": name, "product": product, "received": _text(received), "units": units,
            "expires": None if last is None else _text(last),
            "held_from": None if hold[0] is None else _text(hold[0]),
            "held_until": None if hold[1] is None else _text(hold[1])}


def _order(product, day, units, min_days=0):
    return {"product": product, "date": _text(day), "units": units, "min_days": min_days}


def _products(data):
    return {row["product"] for row in data["batches"] + data["orders"]}


# Kind 3: batches and orders are added at the end of the lists.


def _extras(data, rng):
    count, warn = _day(data["count_on"]), data["warn_days"]
    ids, products = {batch["id"] for batch in data["batches"]}, _products(data)
    batches, orders, handled = [], [], defaultdict(list)

    def add(*batch):
        name = _fresh(ids, rng.choice(["0-", "zz-"]))
        ids.add(name)
        batches.append(_batch(name, *batch))
        return name

    for order in data["orders"]:
        if order["date"] < data["count_on"]:
            handled[order["product"]].append((_day(order["date"]), order["min_days"]))

    # An order dated `count_on` is not handled at all.
    orders.append(_order(rng.choice(sorted(products)) if products else "new", count, rng.randint(1, 3)))

    # Two batches of a new product. An order for one unit more than both hold is turned down, one for all units uses up both.
    pair = _fresh(products, "pair")
    one, two = rng.randint(1, 9), rng.randint(1, 9)
    later = add(pair, count - 2, one, rng.choice([None, count + rng.randint(0, 9)]))
    sooner = add(pair, count - rng.randint(2, 4), two, count - 1)
    orders += [_order(pair, count - 1, units) for units in (one + two + 1, one + two, 1)]

    # Batches received on the day before the count: no order that is handled can use them, and the count covers them.
    others = sorted({batch["product"] for batch in data["batches"]})
    busy = rng.choice(sorted(handled)) if handled else None
    others = [name for name in others if name != busy]
    counted = rng.choice(others) if others else _fresh(products, "count")
    units = [2**i for i in range(6)]
    rng.shuffle(units)
    gain = dict.fromkeys(COUNTS, 0)

    def add_counted(last, *where):
        amount = units.pop()
        add(counted, count - 1, amount, last, rng.choice([(None, None), (count - 1, None), (count, count + 1)]))
        for key in where:
            gain[key] += amount

    add_counted(count - 1, "expired")
    add_counted(count + warn, "on_hand")
    add_counted(None, "on_hand")
    if warn:
        add_counted(count, "on_hand", "expiring")
        add_counted(count + warn - 1, "on_hand", "expiring")
    # A batch received on the day of the count is not covered.
    add(counted, count, units.pop(), count + rng.randint(0, 5))

    # Batches that no handled order of the product can use: one arrives on the day of the last order, one is on hold from the
    # first order through the last, one keeps a day less than any order asks for. And an order listed after all others.
    if busy:
        days = handled[busy]
        first, final = min(days)[0], max(days)[0]
        needed = max(day + keep for day, keep in days)
        size = rng.choice([10_000, max(o["units"] for o in data["orders"] if o["product"] == busy)])
        at_final = min(day + keep for day, keep in days if day == final)
        add(busy, final, size, rng.choice([at_final, needed]))
        add(busy, first - 3, size, rng.choice([needed, first + min(keep for day, keep in days if day == first)]),
            (first, rng.choice([final + 1, None])))
        add(busy, first - 3, size, min(day + keep for day, keep in days) - 1)
        orders.append(_order(busy, final, rng.choice([1, rng.randint(1, 20)])))
    notes = {"pair": [pair, sooner, two, later, one], "counted": counted, "gain": gain, "busy": busy}
    return notes, {**data, "batches": data["batches"] + batches, "orders": data["orders"] + orders}


def _compare_extras(notes, data, output, changed, changed_output):
    old = len(data["orders"])
    # Kind 3. Rules: an order uses a batch only if it has arrived, is not on hold and keeps for `min_days` days; orders with
    # the same date are handled as listed. So the added items have no effect on the orders there were.
    if changed_output["orders"][:old] != output["orders"]:
        return "added batches and orders that can't matter to the earlier orders change them"
    added = changed_output["orders"][old:]
    # Kind 3. Rule: orders dated `count_on` or later are not handled at all.
    if added[0] is not None:
        return "an added order dated count_on is handled"
    # Kind 3. Rules: an order for more than all batches hold is turned down and takes nothing; an order that no single batch has
    # enough for uses up the batches in sequence.
    pair, sooner, two, later, one = notes["pair"]
    if added[1] != []:
        return "an added order for one unit too many is not turned down"
    if added[2] != [{"id": sooner, "units": two}, {"id": later, "units": one}]:
        return "an added order for all units of two added batches does not use them up in sequence"
    if added[3] != []:
        return "an added order is served from batches that are used up"
    # Kind 3. Rules: the count covers batches received before `count_on`, also those on hold; units are expired if the last day
    # is before `count_on`, and expiring if it is one of the `warn_days` days that begin with `count_on`.
    before = {row["product"]: row for row in output["stock"]}
    for row in changed_output["stock"]:
        name = row["product"]
        if name == notes["busy"]:
            continue
        gain = notes["gain"] if name == notes["counted"] else {}
        for key in COUNTS:
            if row[key] - before.get(name, {}).get(key, 0) != gain.get(key, 0):
                return f"added batches do not change {key} by their units"
    return None


# Kind 3: for one order of each product, a batch is added that arrives on the day before it.


def _newcomers(data, rng):
    by_product, ids = defaultdict(dict), {batch["id"] for batch in data["batches"]}
    for number, order in enumerate(data["orders"]):
        if order["date"] < data["count_on"]:
            by_product[order["product"]].setdefault(order["date"], number)
    front, back, notes = [], [], []
    for product, firsts in sorted(by_product.items()):
        number = firsts[rng.choice([max(firsts), rng.choice(sorted(firsts))])]
        order = data["orders"][number]
        day, need = _day(order["date"]), order["units"]
        soonest = day + order["min_days"]
        shelf = [batch for batch in data["batches"]
                 if batch["product"] == product and _last_day(batch["expires"]) >= soonest]
        last, units = soonest, need
        if shelf and rng.random() < 0.75:
            like = rng.choice(shelf)
            last = _last_day(like["expires"]) + rng.choice([0, 0, 0, 1])
            earlier = [o["units"] for o in data["orders"] if o["product"] == product and o["date"] < order["date"]]
            units = rng.choice([need, like["units"], like["units"] - 1,
                                like["units"] - rng.choice(earlier or [0]) + rng.choice([-1, 0, 1])])
        elif rng.random() < 0.3:
            units = need - 1
        units = min(10_000, max(1, units))
        name = _fresh(ids, rng.choice(["0-", "zz-"]))
        ids.add(name)
        hold = rng.choice([(None, None), (day - 1, day), (day + 1, None)])
        batch = _batch(name, product, day - 1, units, None if last >= NEVER else last, hold)
        rng.choice([front, back]).append(batch)
        notes.append([number, name])
    if not notes:
        return None
    return notes, {**data, "batches": front + data["batches"] + back}


def _compare_newcomers(notes, data, output, changed, changed_output):
    place = {batch["id"]: i for i, batch in enumerate(changed["batches"])}
    batches = {batch["id"]: batch for batch in changed["batches"]}
    chosen = {data["orders"][number]["product"]: (number, name) for number, name in notes}
    for i, order in enumerate(data["orders"]):
        # Kind 3. Rule: a batch can be used from the day after it is received, so orders before that stay as they were.
        number, _ = chosen.get(order["product"], (None, None))
        if number is None or order["date"] < data["orders"][number]["date"] or order["date"] >= data["count_on"]:
            if changed_output["orders"][i] != output["orders"][i]:
                return "an added batch changes an order from before it could be used"
    for number, name in notes:
        need, units = data["orders"][number]["units"], batches[name]["units"]
        old, new = output["orders"][number], changed_output["orders"][number]
        whole = [{"id": name, "units": need}]

        def rank(other, left):
            return _last_day(batches[other]["expires"]), left, place[other]

        if units >= need:
            # Kind 3. Rule: an order is taken from a single batch that has enough, the first of them in the sequence: by last
            # day, then fewest units left, then as listed. The added batch has enough.
            if old and len(old) == 1:
                holder = old[0]["id"]
                ahead = rank(name, units) < rank(holder, _left(data, output, number, holder))
                if new != (whole if ahead else old):
                    return "an added batch with enough units is not treated by its place in the sequence"
            elif new != whole:
                return "an order that no single batch had enough for is not taken from an added one that has"
        elif old and len(old) == 1:
            # Kind 3. Rule: an order is taken from a single batch with enough units; the added one has too few.
            if new != old:
                return "an added batch with too few units changes an order taken from a single batch"
        elif old:
            # Kind 3. Rule: the batches are used in sequence, so one that comes after the last one used has no effect, and one
            # that comes before it is used.
            end = old[-1]["id"]
            if rank(name, units) > rank(end, _left(data, output, number, end)):
                if new != old:
                    return "an added batch at the end of the sequence changes a split order"
            elif name not in [part["id"] for part in new or []]:
                return "an added batch ahead in the sequence is not used by a split order"
        elif new and name not in [part["id"] for part in new]:
            # Kind 3. Rule: an order for more than all batches hold is turned down, so only the added units can change that.
            return "an order that was turned down is now served without the added batch"
    return None


# Kind 3: the same input with other names, in another order, on other days, and with months written as days or days as months.


def _shuffled(rows, group, rng):
    """New places for the rows. Rows of the same group keep their order among themselves."""
    places = list(range(len(rows)))
    rng.shuffle(places)
    waiting = defaultdict(list)
    for i in range(len(rows)):
        waiting[group(rows[i])].append(i)
    return [waiting[group(rows[i])].pop(0) for i in places]


def _restated(data, rng):
    products = sorted(_products(data))
    product = dict(zip(products, rng.sample(products, len(products))))
    numbers = rng.sample(range(len(data["batches"])), len(data["batches"]))
    name = {batch["id"]: f"n{number}" for batch, number in zip(data["batches"], numbers)}
    days = [_day(data["count_on"])] + [_day(order["date"]) for order in data["orders"]]
    for batch in data["batches"]:
        days += [_day(batch[key]) for key in ("received", "held_from", "held_until") if batch[key]]
        days += [_last_day(batch["expires"])] if batch["expires"] else []
    by = rng.choice([0, rng.randint(1, 400), -rng.randint(1, 400)])
    if not FIRST <= min(days) + by <= max(days) + by <= FINAL:
        by = 0

    def moved(text):
        return text and _text(_day(text) + by)

    def expiry(text):
        if text is None:
            return None
        last = _text(_last_day(text) + by)
        final = _last_day(last[:7]) == _day(last)
        return last[:7] if final and len(text) == 10 else last

    batches = _shuffled(data["batches"], lambda batch: (batch["product"], _last_day(batch["expires"])), rng)
    orders = _shuffled(data["orders"], lambda order: (order["product"], order["date"]), rng)
    changed = {
        "batches": [{**b, "id": name[b["id"]], "product": product[b["product"]], "received": moved(b["received"]),
                     "expires": expiry(b["expires"]), "held_from": moved(b["held_from"]),
                     "held_until": moved(b["held_until"])} for b in (data["batches"][i] for i in batches)],
        "orders": [{**o, "product": product[o["product"]], "date": moved(o["date"])}
                   for o in (data["orders"][i] for i in orders)],
        "count_on": moved(data["count_on"]), "warn_days": data["warn_days"]}
    return {"name": name, "product": product, "orders": orders}, changed


def _compare_restated(notes, data, output, changed, changed_output):
    # Kind 3. Rules: batches and orders are in no particular order, except that orders with the same date are handled as listed and
    # that batches with the same last day and units left are used as listed; a month stands for its final day.
    for entry, i in zip(changed_output["orders"], notes["orders"]):
        old = output["orders"][i]
        if entry != (old and [{"id": notes["name"][part["id"]], "units": part["units"]} for part in old]):
            return "an order is served otherwise when the same input is listed, named or dated in another way"
    rows = {row["product"]: row for row in changed_output["stock"]}
    for row in output["stock"]:
        if any(rows[notes["product"][row["product"]]][key] != row[key] for key in COUNTS):
            return "the stock differs when the same input is listed, named or dated in another way"
    return None

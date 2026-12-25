"""What must hold for any right answer. The number before each property is its kind in the brief."""
from calendar import monthrange
from datetime import date, timedelta

DAY = timedelta(days=1)
LOW, HIGH = date(2000, 1, 1), date(2099, 12, 31)


def _whole(value, low=0):
    return type(value) is int and value >= low


def _handled(data):
    """The places of the orders by date, those of one date as listed."""
    return sorted(range(len(data["orders"])), key=lambda i: data["orders"][i]["date"])


def check(data, output):
    # 1, "Output": shape and types.
    if type(output) is not dict or set(output) != {"orders", "stock"}:
        return "not an object with the right keys"
    entries, stock, batches = output["orders"], output["stock"], {batch["id"]: batch for batch in data["batches"]}
    if len(entries) != len(data["orders"]):
        return "not one entry per order"
    # 1, "one entry for every product that occurs in batches, in ascending order".
    if [row["product"] for row in stock] != sorted({batch["product"] for batch in data["batches"]}):
        return "not one row of stock per product, in ascending order"
    for row in stock:
        if set(row) != {"product", "on_hand", "expiring", "expired"} or not all(
                _whole(row[key]) for key in ("on_hand", "expiring", "expired")):
            return "a row of stock is not made of whole numbers from 0"
        # 1, "expiring units are also part of on_hand".
        if row["expiring"] > row["on_hand"]:
            return "more units are expiring than on hand"

    left = {name: batch["units"] for name, batch in batches.items()}
    used_up = set()
    for i in _handled(data):
        order, entry = data["orders"][i], entries[i]
        if not entry:
            if entry != [] and entry is not None:
                return "an entry is neither a list nor null"
            continue
        # 1, "orders dated count_on or later are not handled at all": nothing is taken for them.
        if order["date"] >= data["count_on"]:
            return "an order that is not handled takes something"
        names = [part["id"] for part in entry]
        if len(set(names)) < len(names) or any(set(part) != {"id", "units"} or not _whole(part["units"], 1) for part in entry):
            return "an entry names a batch twice, or takes no units from it"
        # 2, "an order for more units than all these batches hold is turned down": what is taken is what was ordered.
        if sum(part["units"] for part in entry) != order["units"]:
            return "an order does not get the units ordered"
        enough = [name for name in names if left[name] >= order["units"]]
        for name in names:
            batch = batches[name]
            # 1, "an order can use a batch of its product if ...": facts about each batch used. A printed month is only
            # compared as a month.
            if batch["product"] != order["product"] or batch["received"] >= order["date"]:
                return "a batch of another product, or one that has not arrived"
            if batch["held_from"] and batch["held_from"] <= order["date"] < (batch["held_until"] or "9"):
                return "a batch on hold is used"
            keep = (date.fromisoformat(order["date"]) + order["min_days"] * DAY).isoformat()
            if batch["expires"] and batch["expires"] < keep[:len(batch["expires"])]:
                return "a batch is used that does not keep long enough"
        # 1, "it is taken from a single batch if one of them has enough units left".
        if len(names) > 1 and enough:
            return "an order is split although one of its batches has enough"
        # 1, "in sequence by their last day, those that don't expire at the end", "the one with the fewest units left first; if
        # equal, the one listed first": the order of the batches in one entry, where both last days are printed alike.
        for one, two in zip(names, names[1:]):
            a, b = batches[one]["expires"], batches[two]["expires"]
            if a is None and b is not None or a and b and a[:min(len(a), len(b))] > b[:min(len(a), len(b))]:
                return "a batch with a later last day is used first"
            if a == b and (left[one], list(batches).index(one)) > (left[two], list(batches).index(two)):
                return "among batches with the same last day the one with more units left is used first"
        for part in entry:
            # 2, no more units leave a batch than it had.
            left[part["id"]] -= part["units"]
            if left[part["id"]] < 0:
                return "more units are taken from a batch than it had"
        # 2, "using up each one before going on to the next".
        if any(left[name] for name in names[:-1]):
            return "a batch is not used up before the next"
    # 2, "it covers the batches received before that day": all units are taken, on hand or expired.
    for row in stock:
        there = sum(left[name] for name, batch in batches.items()
                    if batch["product"] == row["product"] and batch["received"] < data["count_on"])
        if row["on_hand"] + row["expired"] != there:
            return "units are missing from the stock, or too many"
    return None


def _day(text):
    return date.fromisoformat(text)


def _printed_day(expires):
    """The last day of a batch as a date: "if only a month is printed, it is the final day of that month"."""
    if expires is None:
        return None
    if len(expires) == 7:
        return date(int(expires[:4]), int(expires[5:]), monthrange(int(expires[:4]), int(expires[5:]))[1])
    return _day(expires)


def changes(data, rng):
    found = [("written differently", _rewritten(data, rng)), _moved(data, rng), ("items added", _items_added(data, rng))]
    if any(changed := _sold_before(data, rng)):
        found.append(("sold before", {**data, "batches": changed[0], "orders": data["orders"] + changed[1]}))
    return found


def _between(rng, low, high):
    """A day from low to high, mostly one of the two."""
    low, high = max(low, LOW), min(high, HIGH)
    return rng.choice([low, high, low + rng.randint(0, (high - low).days) * DAY])


def _rewritten(data, rng):
    """Every date and limit moves as far as it can without passing an order, a last day or the count."""
    count = _day(data["count_on"])
    order_days = {}
    for order in data["orders"]:
        order_days.setdefault(order["product"], set()).add(_day(order["date"]))
    batches, last_days = [], {}
    for batch in data["batches"]:
        days = sorted(order_days.get(batch["product"], ()))
        batch = dict(batch)

        def gap(day, marks):
            """The days that have the same of these marks before them as `day` has."""
            return (max((mark + DAY for mark in marks if mark < day), default=max(LOW, day - 5 * DAY)),
                    min((mark for mark in marks if mark >= day), default=min(HIGH, day + 5 * DAY)))

        # The first day it counts as there is the day after `received`.
        there = _day(batch["received"]) + DAY
        low, high = gap(there, sorted([*days, count]))
        batch["received"] = (_between(rng, max(low, LOW + DAY), max(high, LOW + DAY)) - DAY).isoformat()

        if batch["held_from"]:
            one = _between(rng, *gap(_day(batch["held_from"]), days))
            if batch["held_until"]:
                two = _between(rng, *gap(_day(batch["held_until"]), days))
            else:
                two = None
            if two is None or one < two:
                batch["held_from"] = one.isoformat()
                if two and two > max(days, default=LOW) and rng.random() < 0.5:
                    two = None
                batch["held_until"] = two and two.isoformat()
        elif rng.random() < 0.7:  # a hold with no order in it
            marks = [LOW, *days]
            place = rng.choice([len(marks) - 1, len(marks) - 1, rng.randrange(len(marks))])
            one = marks[place] + DAY
            two = marks[place + 1] if place + 1 < len(marks) else None
            if two is None and rng.random() < 0.5:
                two = max(count, one) + 3 * DAY
            if one <= HIGH and (two is None or one < two <= HIGH):
                batch["held_from"], batch["held_until"] = one.isoformat(), two and two.isoformat()

        last = _printed_day(batch["expires"])
        if last:
            last_days.setdefault(batch["product"], set()).add(last)
            whole_month = (last + DAY).day == 1
            batch["expires"] = last.isoformat()[:7 if whole_month and rng.random() < 0.3 else 10]
        batches.append(batch)

    def limit(start, days, last_days):
        """Another number of days after `start` that parts the same last days."""
        marks = [(last - start).days for last in last_days]
        low = max((mark + 1 for mark in marks if mark < days), default=0)
        high = min((mark for mark in marks if mark >= days), default=1000)
        return rng.choice([max(0, low), min(1000, high), min(1000, high)])

    orders = [{**order, "min_days": limit(_day(order["date"]), order["min_days"],
                                          last_days.get(order["product"], ()))} for order in data["orders"]]
    everything = set().union(*last_days.values())
    warn = limit(count, data["warn_days"], everything)
    return {"batches": _mixed(rng, batches, "product"), "orders": _mixed(rng, orders, "date"),
            "count_on": data["count_on"], "warn_days": warn}


def _mixed(rng, rows, key):
    """Another order of the rows, in which those with the same `key` keep theirs."""
    keys = [row[key] for row in rows]
    rng.shuffle(keys)
    queues = {}
    for row in rows:
        queues.setdefault(row[key], []).append(row)
    return [queues[value].pop(0) for value in keys]


def _moved(data, rng):
    dates = [_day(data["count_on"]), *(_day(order["date"]) for order in data["orders"])]
    for batch in data["batches"]:
        dates += [_day(batch[key]) for key in ("received", "held_from", "held_until") if batch[key]]
        dates += [_printed_day(batch["expires"])] if batch["expires"] else []
    by = rng.randint(max(-20000, (LOW - min(dates)).days), min(20000, (HIGH - max(dates)).days)) * DAY
    units = [row["units"] for row in data["batches"] + data["orders"]]
    times = rng.randint(1, min(9, 10000 // max(units, default=1)))

    def moved(text):
        return text and (_day(text) + by).isoformat()

    batches = []
    for batch in data["batches"]:
        last = _printed_day(batch["expires"])
        batches.append({**batch, **{key: moved(batch[key]) for key in ("received", "held_from", "held_until")},
                        "units": batch["units"] * times, "expires": last and (last + by).isoformat()})
    orders = [{**order, "date": moved(order["date"]), "units": order["units"] * times} for order in data["orders"]]
    return f"moved, units times {times}", {"batches": batches, "orders": orders, "count_on": moved(data["count_on"]),
                                           "warn_days": data["warn_days"]}


def _items_added(data, rng):
    count = _day(data["count_on"])
    products = sorted({batch["product"] for batch in data["batches"]}) or ["new"]
    product = rng.choice(products)
    dates = [order["date"] for order in data["orders"]] or [data["count_on"]]
    orders = [{"product": "unknown", "date": rng.choice(dates), "units": 1, "min_days": 0},
              {"product": rng.choice(products), "date": data["count_on"], "units": 1, "min_days": 0}]
    if sum(batch["units"] for batch in data["batches"] if batch["product"] == product) < 10000:
        orders.append({"product": product, "date": rng.choice(dates), "units": 10000, "min_days": 0})
    batches = []
    # Received on the day before the count, so no order that is handled can use them. The last one comes too late.
    ends = [count - DAY, count, count + (data["warn_days"] - 1) * DAY, count + data["warn_days"] * DAY, None, count + DAY]
    for n, end in enumerate(ends):
        held = n % 2 == 1
        if count - 2 * DAY >= LOW and (end is None or LOW <= end <= HIGH):
            batches.append({"id": f"new-{n}", "product": rng.choice([product, "new"]),
                            "received": (count - (0 if n == 5 else 1) * DAY).isoformat(), "units": 3 ** n,
                            "expires": end and end.isoformat(),
                            "held_from": (count - DAY).isoformat() if held else None, "held_until": None})
    return {**data, "batches": data["batches"] + batches, "orders": data["orders"] + orders}


def _sold_before(data, rng):
    """For each product a batch that arrives earlier with more units, and an order for these before any other batch of the
    product can be used."""
    batches, orders = list(data["batches"]), []
    for product in sorted({batch["product"] for batch in batches}):
        places = [i for i, batch in enumerate(batches) if batch["product"] == product]
        first = min(batches[i]["received"] for i in places)
        dates = [order["date"] for order in data["orders"] if order["product"] == product]
        rng.shuffle(places)
        for i in places:
            batch = batches[i]
            held = batch["held_from"] and batch["held_from"] <= first < (batch["held_until"] or "9")
            keeps = batch["expires"] is None or batch["expires"] >= first[:len(batch["expires"])]
            in_time = batch["received"] < data["count_on"] and all(batch["received"] < day for day in dates)
            if first > "2000-01-01" and keeps and in_time and not held:
                units = rng.randint(1, min(40, 10000 - batch["units"])) if batch["units"] < 10000 else 0
                if units:
                    batches[i] = {**batch, "received": (_day(first) - DAY).isoformat(), "units": batch["units"] + units}
                    orders.append({"product": product, "date": first, "units": units, "min_days": 0})
                break
    return (batches, orders) if orders else ()


def compare(name, data, output, changed, changed_output):
    old, new = output["orders"], changed_output["orders"]
    if name == "written differently":
        # 3. None of this has an effect: a printed month or its final day; another `received` ("can be used from the next day
        # on"), another start or end of a hold ("held_from is the first day", "held_until is the day on which it can be
        # used again") or a new hold, all without passing an order; a hold during the count ("including those in batches on
        # hold"); another min_days or warn_days that parts the same last days; another order of the orders of different
        # dates and of the batches of different products.
        pairs = zip(_handled(data), _handled(changed))
        if any(old[i] != new[j] for i, j in pairs) or output["stock"] != changed_output["stock"]:
            return "the same batches and orders, written differently, have another result"
        return None
    if name.startswith("moved"):
        # 3: all dates move by the same number of days, and all units are multiplied.
        times = int(name.split()[-1])
        want = [entry and [{**part, "units": part["units"] * times} for part in entry] for entry in old]
        stock = [{key: value if key == "product" else value * times for key, value in row.items()} for row in output["stock"]]
        if want != new or stock != changed_output["stock"]:
            return "moving all dates and multiplying all units has another effect than that"
        return None
    if old != new[:len(old)]:
        return "orders or batches that can have no effect on other orders changed one"
    if name == "sold before":
        # 3, "the one with the fewest units left at that moment": a batch arrives earlier and with more units, and these are
        # sold before anything else happens to the product, when no other batch of it can be used. What is left is as before.
        added = changed["orders"][len(old):]
        for order, entry in zip(added, new[len(old):]):
            batch = next(b for a, b in zip(data["batches"], changed["batches"]) if a != b and b["product"] == order["product"])
            if entry != [{"id": batch["id"], "units": order["units"]}]:
                return "an order is not served from the only batch there is"
        return None if output["stock"] == changed_output["stock"] else "units sold before all other orders changed the stock"
    # 3, added orders: "turned down. It takes nothing", and "orders dated count_on or later are not handled".
    if new[len(old)] == [] and data["orders"] and changed["orders"][len(old)]["date"] >= data["count_on"]:
        return "an order on or after the day of the count is handled"
    if new[len(old) + 1] is not None or any(new[len(old) + 2:]) or new[len(old)]:
        return "an order that can't be met, or on the day of the count, is met"
    # 3, added batches that no order can use: their units are expired if their "last day is before count_on" and else on hand,
    # also on hold, and expiring if the last day is "one of the warn_days days that begin with count_on". A batch received on
    # the day of the count is not covered.
    count = _day(data["count_on"])
    stock = {row["product"]: dict(row) for row in output["stock"]}
    for batch in changed["batches"][len(data["batches"]):]:
        row = stock.setdefault(batch["product"], {"product": batch["product"], "on_hand": 0, "expiring": 0, "expired": 0})
        if batch["received"] == data["count_on"]:
            continue
        days = batch["expires"] and (_day(batch["expires"]) - count).days
        row["expired" if days is not None and days < 0 else "on_hand"] += batch["units"]
        row["expiring"] += batch["units"] if days is not None and 0 <= days < data["warn_days"] else 0
    if [stock[product] for product in sorted(stock)] != changed_output["stock"]:
        return "batches received just before the count change the stock by a wrong number"
    return None

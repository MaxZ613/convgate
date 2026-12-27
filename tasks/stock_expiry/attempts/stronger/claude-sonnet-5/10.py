from datetime import date, timedelta
import calendar

def parse_date(s):
    y, m, d = s.split('-')
    return date(int(y), int(m), int(d))

def parse_expires(s):
    if s is None:
        return None
    parts = s.split('-')
    if len(parts) == 2:
        y, m = int(parts[0]), int(parts[1])
        last = calendar.monthrange(y, m)[1]
        return date(y, m, last)
    else:
        return parse_date(s)

def solve(data):
    batches_in = data["batches"]
    orders_in = data["orders"]
    count_on = parse_date(data["count_on"])
    warn_days = data["warn_days"]

    batches = []
    for idx, b in enumerate(batches_in):
        received = parse_date(b["received"])
        expires = parse_expires(b["expires"])
        held_from = parse_date(b["held_from"]) if b["held_from"] else None
        held_until = parse_date(b["held_until"]) if b["held_until"] else None
        batches.append({
            "id": b["id"],
            "product": b["product"],
            "received": received,
            "units_left": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "orig_idx": idx,
        })

    # order orders by date, then by original listing order
    order_list = []
    for idx, o in enumerate(orders_in):
        order_list.append({
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
            "orig_idx": idx,
        })

    # stable sort by date, preserving original order for ties
    sorted_orders = sorted(order_list, key=lambda o: (o["date"], o["orig_idx"]))

    results = [None] * len(orders_in)

    for o in sorted_orders:
        if o["date"] >= count_on:
            # not handled
            results[o["orig_idx"]] = None
            continue

        order_date = o["date"]
        min_days = o["min_days"]
        product = o["product"]
        units_needed = o["units"]

        # find eligible batches
        eligible = []
        for b in batches:
            if b["product"] != product:
                continue
            if b["units_left"] <= 0:
                continue
            # must have arrived: received before order_date (can be used from next day on)
            if not (b["received"] < order_date):
                continue
            # not on hold on day of order
            on_hold = False
            if b["held_from"] is not None:
                if b["held_until"] is None:
                    if order_date >= b["held_from"]:
                        on_hold = True
                else:
                    if b["held_from"] <= order_date < b["held_until"]:
                        on_hold = True
            if on_hold:
                continue
            # last day at least min_days days after order date
            if b["expires"] is not None:
                if not (b["expires"] >= order_date + timedelta(days=min_days)):
                    continue
            eligible.append(b)

        # sort eligible by: last day earliest first, non-expiring at end
        # among same last day, fewest units left first, then orig_idx
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["units_left"], b["orig_idx"])
            else:
                return (0, b["expires"], b["units_left"], b["orig_idx"])

        eligible.sort(key=sort_key)

        total_available = sum(b["units_left"] for b in eligible)

        if total_available < units_needed:
            results[o["orig_idx"]] = []
            continue

        # try to find single batch with enough units
        chosen_single = None
        for b in eligible:
            if b["units_left"] >= units_needed:
                chosen_single = b
                break

        taken = []
        if chosen_single is not None:
            chosen_single["units_left"] -= units_needed
            taken.append({"id": chosen_single["id"], "units": units_needed})
        else:
            remaining = units_needed
            for b in eligible:
                if remaining <= 0:
                    break
                if b["units_left"] <= 0:
                    continue
                take = min(b["units_left"], remaining)
                b["units_left"] -= take
                remaining -= take
                taken.append({"id": b["id"], "units": take})

        results[o["orig_idx"]] = taken

    # Now compute stock counts
    products = set()
    for b in batches_in:
        products.add(b["product"])

    product_stock = {p: {"on_hand": 0, "expiring": 0, "expired": 0} for p in products}

    warn_end = count_on + timedelta(days=warn_days)  # exclusive? let's check: warn_days days that begin with count_on itself
    # "expiring if the last day of their batch is one of the warn_days days that begin with count_on itself"
    # so the window is [count_on, count_on + warn_days - 1] if warn_days >= 1, else empty
    for b in batches:
        if b["received"] >= count_on:
            continue  # not yet received before count_on
        units = b["units_left"]
        if units <= 0:
            continue
        product = b["product"]
        if b["expires"] is not None and b["expires"] < count_on:
            product_stock[product]["expired"] += units
        else:
            product_stock[product]["on_hand"] += units
            if b["expires"] is not None:
                if warn_days > 0:
                    window_end = count_on + timedelta(days=warn_days - 1)
                    if count_on <= b["expires"] <= window_end:
                        product_stock[product]["expiring"] += units

    stock_list = []
    for p in sorted(product_stock.keys()):
        s = product_stock[p]
        stock_list.append({
            "product": p,
            "on_hand": s["on_hand"],
            "expiring": s["expiring"],
            "expired": s["expired"],
        })

    return {
        "orders": results,
        "stock": stock_list,
    }

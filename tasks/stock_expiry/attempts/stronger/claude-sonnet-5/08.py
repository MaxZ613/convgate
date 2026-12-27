import json
from datetime import date, timedelta
import calendar


def parse_date(s):
    y, m, d = s.split('-')
    return date(int(y), int(m), int(d))


def parse_expiry(s):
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
        expires = parse_expiry(b["expires"])
        held_from = parse_date(b["held_from"]) if b["held_from"] else None
        held_until = parse_date(b["held_until"]) if b["held_until"] else None
        batches.append({
            "id": b["id"],
            "product": b["product"],
            "received": received,
            "units_initial": b["units"],
            "units_left": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "orig_index": idx,
        })

    # sort orders by date, preserving original listing order for ties
    order_list = []
    for idx, o in enumerate(orders_in):
        order_list.append({
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
            "orig_index": idx,
        })

    # process in date order, stable sort keeps original order for ties
    processing_order = sorted(range(len(order_list)), key=lambda i: (order_list[i]["date"], i))

    results = [None] * len(order_list)

    def is_on_hold(batch, day):
        hf = batch["held_from"]
        hu = batch["held_until"]
        if hf is None:
            return False
        if hu is None:
            return day >= hf
        return hf <= day < hu

    for i in processing_order:
        o = order_list[i]
        od = o["date"]
        if od >= count_on:
            results[i] = None
            continue

        # find eligible batches
        eligible = []
        for b in batches:
            if b["product"] != o["product"]:
                continue
            if b["units_left"] <= 0:
                continue
            # received as described: can be used for orders from next day on
            if not (b["received"] < od):
                continue
            if is_on_hold(b, od):
                continue
            if b["expires"] is not None:
                last_day_ok = b["expires"] >= od + timedelta(days=o["min_days"])
                if not last_day_ok:
                    continue
            eligible.append(b)

        # sort by sequence: last day earliest first, no-expiry at end
        # among same last day / no expiry: fewest units left first, then orig_index
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["units_left"], b["orig_index"])
            else:
                return (0, b["expires"], b["units_left"], b["orig_index"])

        eligible.sort(key=sort_key)

        total_available = sum(b["units_left"] for b in eligible)
        needed = o["units"]

        if total_available < needed:
            results[i] = []
            continue

        # try single batch that can cover all
        single = None
        for b in eligible:
            if b["units_left"] >= needed:
                single = b
                break

        taken = []
        if single is not None:
            single["units_left"] -= needed
            taken.append({"id": single["id"], "units": needed})
        else:
            remaining = needed
            for b in eligible:
                if remaining <= 0:
                    break
                if b["units_left"] <= 0:
                    continue
                use = min(b["units_left"], remaining)
                b["units_left"] -= use
                taken.append({"id": b["id"], "units": use})
                remaining -= use

        results[i] = taken

    # stock count
    products = sorted(set(b["product"] for b in batches_in))
    stock_map = {p: {"on_hand": 0, "expiring": 0, "expired": 0} for p in products}

    warn_end = count_on + timedelta(days=warn_days)  # exclusive-ish; need warn_days days starting count_on

    for b in batches:
        if not (b["received"] < count_on):
            continue
        units = b["units_left"]
        if units <= 0:
            continue
        if b["expires"] is not None and b["expires"] < count_on:
            stock_map[b["product"]]["expired"] += units
        else:
            stock_map[b["product"]]["on_hand"] += units
            if b["expires"] is not None:
                # expiring if last day is one of warn_days days starting with count_on
                if count_on <= b["expires"] < count_on + timedelta(days=warn_days):
                    stock_map[b["product"]]["expiring"] += units

    stock_out = []
    for p in products:
        s = stock_map[p]
        stock_out.append({
            "product": p,
            "on_hand": s["on_hand"],
            "expiring": s["expiring"],
            "expired": s["expired"],
        })

    return {"orders": results, "stock": stock_out}

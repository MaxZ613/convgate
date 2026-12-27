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

    # prepare batch state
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
            "units": b["units"],
            "remaining": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "orig_index": idx,
        })

    # sort orders by date, then original order
    order_entries = []
    for idx, o in enumerate(orders_in):
        order_entries.append({
            "orig_index": idx,
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
        })

    # we need to process orders in date order (stable for same date, by listed order)
    sorted_orders = sorted(order_entries, key=lambda x: (x["date"], x["orig_index"]))

    results = [None] * len(orders_in)

    for oe in sorted_orders:
        od = oe["date"]
        if od >= count_on:
            # not handled
            results[oe["orig_index"]] = None
            continue

        product = oe["product"]
        min_days = oe["min_days"]
        units_needed = oe["units"]

        # find eligible batches
        eligible = []
        for b in batches:
            if b["product"] != product:
                continue
            if b["remaining"] <= 0:
                continue
            # received as described: batch received on one day can be used for orders from next day on
            if not (b["received"] < od):
                continue
            # not on hold on day of order
            if b["held_from"] is not None:
                hf = b["held_from"]
                hu = b["held_until"]
                if hu is None:
                    # still on hold forever (from held_from on)
                    if od >= hf:
                        continue
                else:
                    if hf <= od < hu:
                        continue
            # last day at least min_days days after the order day
            if b["expires"] is not None:
                if not (b["expires"] >= od + timedelta(days=min_days)):
                    continue
            eligible.append(b)

        # sort eligible by: last day asc (None/no-expire at end), then units remaining asc, then orig_index
        def sort_key(b):
            exp = b["expires"]
            if exp is None:
                return (1, date.max, b["remaining"], b["orig_index"])
            else:
                return (0, exp, b["remaining"], b["orig_index"])

        eligible.sort(key=sort_key)

        total_available = sum(b["remaining"] for b in eligible)

        if total_available < units_needed:
            results[oe["orig_index"]] = []
            continue

        # try single batch first
        chosen_single = None
        for b in eligible:
            if b["remaining"] >= units_needed:
                chosen_single = b
                break

        taken = []
        if chosen_single is not None:
            chosen_single["remaining"] -= units_needed
            taken.append({"id": chosen_single["id"], "units": units_needed})
        else:
            remaining_needed = units_needed
            for b in eligible:
                if remaining_needed <= 0:
                    break
                if b["remaining"] <= 0:
                    continue
                take = min(b["remaining"], remaining_needed)
                b["remaining"] -= take
                remaining_needed -= take
                taken.append({"id": b["id"], "units": take})

        results[oe["orig_index"]] = taken

    # stock count
    products = sorted(set(b["product"] for b in batches_in))
    stock_map = {}
    for p in products:
        stock_map[p] = {"product": p, "on_hand": 0, "expiring": 0, "expired": 0}

    for b in batches:
        if b["received"] >= count_on:
            continue
        rem = b["remaining"]
        if rem <= 0:
            continue
        exp = b["expires"]
        if exp is not None and exp < count_on:
            stock_map[b["product"]]["expired"] += rem
        else:
            stock_map[b["product"]]["on_hand"] += rem
            if exp is not None:
                warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else count_on - timedelta(days=1)
                if warn_days > 0 and count_on <= exp <= warn_end:
                    stock_map[b["product"]]["expiring"] += rem

    stock_list = [stock_map[p] for p in products]

    return {"orders": results, "stock": stock_list}

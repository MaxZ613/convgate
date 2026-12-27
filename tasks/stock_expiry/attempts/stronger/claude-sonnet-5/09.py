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

    # batch state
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
    order_list = []
    for idx, o in enumerate(orders_in):
        order_list.append({
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
            "orig_index": idx,
        })

    # stable sort by date (original order preserved for ties due to stable sort)
    processing_order = sorted(range(len(order_list)), key=lambda i: (order_list[i]["date"], i))

    results = [None] * len(order_list)

    for oi in processing_order:
        o = order_list[oi]
        if o["date"] >= count_on:
            results[oi] = None
            continue

        order_date = o["date"]
        min_days = o["min_days"]
        product = o["product"]

        # find eligible batches
        eligible = []
        for b in batches:
            if b["product"] != product:
                continue
            if b["remaining"] <= 0:
                continue
            # batch received on one day can be used for orders from next day on
            if not (b["received"] < order_date):
                continue
            # not on hold on day of order
            on_hold = False
            if b["held_from"] is not None:
                hf = b["held_from"]
                hu = b["held_until"]
                if hu is None:
                    if order_date >= hf:
                        on_hold = True
                else:
                    if hf <= order_date < hu:
                        on_hold = True
            if on_hold:
                continue
            # last day at least min_days days after order date
            if b["expires"] is not None:
                if (b["expires"] - order_date).days < min_days:
                    continue
            eligible.append(b)

        # sort sequence: by last day (earliest first), no-expiry at end
        # among same last day / no expiry: fewest units left first, then orig_index
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["remaining"], b["orig_index"])
            else:
                return (0, b["expires"], b["remaining"], b["orig_index"])

        eligible.sort(key=sort_key)

        total_available = sum(b["remaining"] for b in eligible)
        units_needed = o["units"]

        if total_available < units_needed:
            results[oi] = []
            continue

        # try single batch first
        chosen = None
        for b in eligible:
            if b["remaining"] >= units_needed:
                chosen = b
                break

        taken = []
        if chosen is not None:
            chosen["remaining"] -= units_needed
            taken.append({"id": chosen["id"], "units": units_needed})
        else:
            remaining_needed = units_needed
            for b in eligible:
                if remaining_needed <= 0:
                    break
                take = min(b["remaining"], remaining_needed)
                if take > 0:
                    b["remaining"] -= take
                    taken.append({"id": b["id"], "units": take})
                    remaining_needed -= take

        results[oi] = taken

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
        if b["expires"] is not None and b["expires"] < count_on:
            stock_map[b["product"]]["expired"] += rem
        else:
            stock_map[b["product"]]["on_hand"] += rem
            if b["expires"] is not None:
                delta = (b["expires"] - count_on).days
                if 0 <= delta < warn_days:
                    stock_map[b["product"]]["expiring"] += rem

    stock_list = [stock_map[p] for p in products]

    return {"orders": results, "stock": stock_list}

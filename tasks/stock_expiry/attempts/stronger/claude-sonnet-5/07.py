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
        last_day = calendar.monthrange(y, m)[1]
        return date(y, m, last_day)
    else:
        return parse_date(s)

def solve(data):
    batches_in = data["batches"]
    orders_in = data["orders"]
    count_on = parse_date(data["count_on"])
    warn_days = data["warn_days"]

    # parse batches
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
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "remaining": b["units"],
            "orig_index": idx,
        })

    # parse orders, keep original order with dates for sorting
    orders = []
    for idx, o in enumerate(orders_in):
        orders.append({
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
            "orig_index": idx,
        })

    # sort orders by date, then by original index (stable)
    order_sequence = sorted(range(len(orders)), key=lambda i: (orders[i]["date"], i))

    results = [None] * len(orders)

    for oi in order_sequence:
        o = orders[oi]
        if o["date"] >= count_on:
            results[oi] = None
            continue

        order_date = o["date"]
        min_days = o["min_days"]

        # find eligible batches
        eligible = []
        for b in batches:
            if b["product"] != o["product"]:
                continue
            if b["remaining"] <= 0:
                continue
            # must have arrived: received before order date (can be used from next day on)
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
            # last day check
            if b["expires"] is not None:
                last_day = b["expires"]
                required_last_day = order_date + timedelta(days=min_days)
                if last_day < required_last_day:
                    continue
            eligible.append(b)

        # sort eligible by: last day (earliest first, non-expiring last), then units remaining (fewest first), then orig_index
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

        # check if single batch can satisfy
        single_batch = None
        for b in eligible:
            if b["remaining"] >= units_needed:
                single_batch = b
                break

        taken = []
        if single_batch is not None:
            single_batch["remaining"] -= units_needed
            taken.append({"id": single_batch["id"], "units": units_needed})
        else:
            remaining_needed = units_needed
            for b in eligible:
                if remaining_needed <= 0:
                    break
                if b["remaining"] <= 0:
                    continue
                take = min(b["remaining"], remaining_needed)
                if take > 0:
                    b["remaining"] -= take
                    taken.append({"id": b["id"], "units": take})
                    remaining_needed -= take

        results[oi] = taken

    # stock count
    products = set(b["product"] for b in batches_in)
    stock_map = {}
    for p in products:
        stock_map[p] = {"product": p, "on_hand": 0, "expiring": 0, "expired": 0}

    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None

    for b in batches:
        if b["received"] >= count_on:
            continue
        rem = b["remaining"]
        if rem <= 0:
            continue
        product = b["product"]
        if b["expires"] is not None and b["expires"] < count_on:
            stock_map[product]["expired"] += rem
        else:
            stock_map[product]["on_hand"] += rem
            if b["expires"] is not None and warn_days > 0:
                if count_on <= b["expires"] <= warn_end:
                    stock_map[product]["expiring"] += rem

    stock_list = [stock_map[p] for p in sorted(stock_map.keys())]

    return {"orders": results, "stock": stock_list}

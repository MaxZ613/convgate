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
    batches = data["batches"]
    orders = data["orders"]
    count_on = parse_date(data["count_on"])
    warn_days = data["warn_days"]

    binfo = []
    for idx, b in enumerate(batches):
        received = parse_date(b["received"])
        expires = parse_expiry(b["expires"])
        held_from = parse_date(b["held_from"]) if b["held_from"] else None
        held_until = parse_date(b["held_until"]) if b["held_until"] else None
        binfo.append({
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

    # sort orders by date, then original order (stable sort)
    order_items = []
    for idx, o in enumerate(orders):
        order_items.append({
            "orig_index": idx,
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
        })

    # stable sort by date
    sorted_orders = sorted(order_items, key=lambda x: (x["date"], x["orig_index"]))

    results = [None] * len(orders)

    for o in sorted_orders:
        odate = o["date"]
        if odate >= count_on:
            # not handled
            continue

        product = o["product"]
        min_days = o["min_days"]
        units_needed = o["units"]

        # find eligible batches
        eligible = []
        for b in binfo:
            if b["product"] != product:
                continue
            if b["remaining"] <= 0:
                continue
            if b["received"] >= odate:
                continue  # must have arrived before odate (received on one day, usable from next day)
            # check hold status on odate
            on_hold = False
            if b["held_from"] is not None:
                if b["held_until"] is None:
                    on_hold = (odate >= b["held_from"])
                else:
                    on_hold = (b["held_from"] <= odate < b["held_until"])
            if on_hold:
                continue
            # check min_days
            if b["expires"] is not None:
                last_day = b["expires"]
                required = odate + timedelta(days=min_days)
                if last_day < required:
                    continue
            eligible.append(b)

        # sort eligible by sequence rule
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["remaining"], b["orig_index"])
            else:
                return (0, b["expires"], b["remaining"], b["orig_index"])

        eligible.sort(key=sort_key)

        total_available = sum(b["remaining"] for b in eligible)

        if total_available < units_needed:
            results[o["orig_index"]] = []
            continue

        # try single batch first
        single_found = None
        for b in eligible:
            if b["remaining"] >= units_needed:
                single_found = b
                break

        taken = []
        if single_found is not None:
            single_found["remaining"] -= units_needed
            taken.append({"id": single_found["id"], "units": units_needed})
        else:
            remaining_needed = units_needed
            for b in eligible:
                if remaining_needed <= 0:
                    break
                take = min(b["remaining"], remaining_needed)
                if take > 0:
                    b["remaining"] -= take
                    remaining_needed -= take
                    taken.append({"id": b["id"], "units": take})

        results[o["orig_index"]] = taken

    # stock count
    products = sorted(set(b["product"] for b in batches))
    stock_map = {p: {"on_hand": 0, "expiring": 0, "expired": 0} for p in products}

    for b in binfo:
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
                warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None
                if warn_days > 0 and count_on <= b["expires"] <= warn_end:
                    stock_map[b["product"]]["expiring"] += rem

    stock_list = []
    for p in products:
        s = stock_map[p]
        stock_list.append({
            "product": p,
            "on_hand": s["on_hand"],
            "expiring": s["expiring"],
            "expired": s["expired"],
        })

    return {"orders": results, "stock": stock_list}

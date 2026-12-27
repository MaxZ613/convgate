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
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": received,
            "units_initial": b["units"],
            "units_left": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
        })

    # sort orders by date, then original order
    order_list = []
    for i, o in enumerate(orders_in):
        order_list.append({
            "idx": i,
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
        })

    # stable sort by date
    sorted_orders = sorted(order_list, key=lambda x: (x["date"], x["idx"]))

    results = [None] * len(orders_in)

    def is_on_hold(batch, d):
        if batch["held_from"] is None:
            return False
        if batch["held_until"] is None:
            return d >= batch["held_from"]
        return batch["held_from"] <= d < batch["held_until"]

    for o in sorted_orders:
        if o["date"] >= count_on:
            # not handled
            results[o["idx"]] = None
            continue

        d = o["date"]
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
            if b["received"] >= d:
                continue
            if is_on_hold(b, d):
                continue
            if b["expires"] is not None:
                if (b["expires"] - d).days < min_days:
                    continue
            eligible.append(b)

        # sort by sequence: last day ascending, non-expiring at end
        # among same last day (or both non-expiring), fewest units left first
        # then original listed order (idx)
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["units_left"], b["idx"])
            else:
                return (0, b["expires"], b["units_left"], b["idx"])

        eligible.sort(key=sort_key)

        total_available = sum(b["units_left"] for b in eligible)

        if total_available < units_needed:
            results[o["idx"]] = []
            continue

        # check if single batch can satisfy
        single = None
        for b in eligible:
            if b["units_left"] >= units_needed:
                single = b
                break

        taken = []
        if single is not None:
            single["units_left"] -= units_needed
            taken.append({"id": single["id"], "units": units_needed})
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

        results[o["idx"]] = taken

    # stock count
    products = sorted(set(b["product"] for b in batches_in))
    stock_map = {}
    for p in products:
        stock_map[p] = {"product": p, "on_hand": 0, "expiring": 0, "expired": 0}

    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None

    for b in batches:
        if b["received"] >= count_on:
            continue
        units_left = b["units_left"]
        if units_left <= 0:
            continue
        if b["expires"] is not None and b["expires"] < count_on:
            stock_map[b["product"]]["expired"] += units_left
        else:
            stock_map[b["product"]]["on_hand"] += units_left
            if b["expires"] is not None and warn_days > 0:
                if count_on <= b["expires"] <= warn_end:
                    stock_map[b["product"]]["expiring"] += units_left

    stock_list = [stock_map[p] for p in products]

    return {"orders": results, "stock": stock_list}

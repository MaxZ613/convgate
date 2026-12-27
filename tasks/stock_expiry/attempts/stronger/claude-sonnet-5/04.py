import json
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
        last_day = calendar.monthrange(y, m)[1]
        return date(y, m, last_day)
    else:
        y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
        return date(y, m, d)

def solve(data):
    batches_in = data["batches"]
    orders_in = data["orders"]
    count_on = parse_date(data["count_on"])
    warn_days = data["warn_days"]

    # batch state
    batches = []
    for idx, b in enumerate(batches_in):
        received = parse_date(b["received"])
        expires = parse_expires(b["expires"])
        held_from = parse_date(b["held_from"]) if b["held_from"] else None
        held_until = parse_date(b["held_until"]) if b["held_until"] else None
        batches.append({
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": received,
            "units": b["units"],
            "remaining": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
        })

    # sort orders by date, then original order (stable sort)
    order_entries = []
    for i, o in enumerate(orders_in):
        order_entries.append({
            "orig_idx": i,
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
        })

    # stable sort by date
    sorted_orders = sorted(order_entries, key=lambda x: (x["date"], x["orig_idx"]))

    results = [None] * len(orders_in)

    for oe in sorted_orders:
        od = oe["date"]
        if od >= count_on:
            # not handled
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
            # must have arrived: received before order date (received day doesn't count, next day on)
            if not (b["received"] < od):
                continue
            # not on hold on day of order
            on_hold = False
            if b["held_from"] is not None:
                if b["held_until"] is None:
                    if od >= b["held_from"]:
                        on_hold = True
                else:
                    if b["held_from"] <= od < b["held_until"]:
                        on_hold = True
            if on_hold:
                continue
            # last day at least min_days after order date
            if b["expires"] is not None:
                if (b["expires"] - od).days < min_days:
                    continue
            eligible.append(b)

        # sort eligible by sequence: last day earliest first, non-expiring at end
        # among same last day (or both non-expiring), fewest units remaining first, then original idx
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["remaining"], b["idx"])
            else:
                return (0, b["expires"], b["remaining"], b["idx"])

        eligible.sort(key=sort_key)

        total_available = sum(b["remaining"] for b in eligible)

        if total_available < units_needed:
            results[oe["orig_idx"]] = []
            continue

        # check if single batch can satisfy
        single = None
        for b in eligible:
            if b["remaining"] >= units_needed:
                single = b
                break

        taken = []
        if single is not None:
            single["remaining"] -= units_needed
            taken.append({"id": single["id"], "units": units_needed})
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

        results[oe["orig_idx"]] = taken

    # stock count
    products = sorted(set(b["product"] for b in batches_in))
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
        if b["expires"] is not None and b["expires"] < count_on:
            stock_map[b["product"]]["expired"] += rem
        else:
            stock_map[b["product"]]["on_hand"] += rem
            if b["expires"] is not None and warn_days > 0:
                if count_on <= b["expires"] <= warn_end:
                    stock_map[b["product"]]["expiring"] += rem

    stock_list = [stock_map[p] for p in products]

    return {"orders": results, "stock": stock_list}

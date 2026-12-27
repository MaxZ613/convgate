from datetime import date, timedelta
import calendar

def parse_date(s):
    y, m, d = map(int, s.split('-'))
    return date(y, m, d)

def parse_expires(s):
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
            "units": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "remaining": b["units"],
            "orig_index": idx,
        })

    # prepare orders with original index, sort by date then listed order
    orders = []
    for idx, o in enumerate(orders_in):
        orders.append({
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
            "orig_index": idx,
        })

    # stable sort by date, keep original order for ties
    order_seq = sorted(range(len(orders)), key=lambda i: (orders[i]["date"], i))

    results = [None] * len(orders)

    for oi in order_seq:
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
            if b["held_from"] is not None:
                hf = b["held_from"]
                hu = b["held_until"]
                if hu is None:
                    # still on hold
                    if order_date >= hf:
                        continue
                else:
                    if hf <= order_date < hu:
                        continue
            # last day at least min_days after order date
            if b["expires"] is not None:
                last_day = b["expires"]
                if not (last_day >= order_date + timedelta(days=min_days)):
                    continue
            eligible.append(b)

        # sort by last day (None = infinity), then by remaining units, then by orig_index
        def sort_key(b):
            expires = b["expires"]
            if expires is None:
                return (1, date.max, b["remaining"], b["orig_index"])
            else:
                return (0, expires, b["remaining"], b["orig_index"])

        eligible.sort(key=sort_key)

        total_available = sum(b["remaining"] for b in eligible)
        units_needed = o["units"]

        if total_available < units_needed:
            results[oi] = []
            continue

        # try to find single batch that covers all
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

        results[oi] = taken

    # stock count
    products = sorted(set(b["product"] for b in batches))
    stock = []
    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None

    for p in products:
        on_hand = 0
        expiring = 0
        expired = 0
        for b in batches:
            if b["product"] != p:
                continue
            if not (b["received"] < count_on):
                continue
            rem = b["remaining"]
            if rem <= 0:
                continue
            expires = b["expires"]
            if expires is not None and expires < count_on:
                expired += rem
            else:
                on_hand += rem
                if expires is not None and warn_days > 0:
                    if count_on <= expires <= warn_end:
                        expiring += rem

        stock.append({
            "product": p,
            "on_hand": on_hand,
            "expiring": expiring,
            "expired": expired,
        })

    return {"orders": results, "stock": stock}

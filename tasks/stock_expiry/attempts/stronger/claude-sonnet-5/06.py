from datetime import date, datetime, timedelta
import calendar

def parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()

def parse_expires(s):
    if s is None:
        return None
    parts = s.split("-")
    if len(parts) == 2:
        y, m = int(parts[0]), int(parts[1])
        last_day = calendar.monthrange(y, m)[1]
        return date(y, m, last_day)
    else:
        return parse_date(s)

def solve(data):
    batches = data["batches"]
    orders = data["orders"]
    count_on = parse_date(data["count_on"])
    warn_days = data["warn_days"]

    # prepare batch state
    batch_info = {}
    for idx, b in enumerate(batches):
        bid = b["id"]
        received = parse_date(b["received"])
        expires = parse_expires(b["expires"]) if b["expires"] is not None else None
        held_from = parse_date(b["held_from"]) if b["held_from"] is not None else None
        held_until = parse_date(b["held_until"]) if b["held_until"] is not None else None
        batch_info[bid] = {
            "id": bid,
            "product": b["product"],
            "received": received,
            "units_left": b["units"],
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "order_idx": idx,
        }

    # sort orders by date, preserving original order for ties
    order_list = []
    for i, o in enumerate(orders):
        order_list.append({
            "idx": i,
            "product": o["product"],
            "date": parse_date(o["date"]),
            "units": o["units"],
            "min_days": o["min_days"],
        })

    order_list.sort(key=lambda x: (x["date"], x["idx"]))

    results = [None] * len(orders)

    for o in order_list:
        if o["date"] >= count_on:
            results[o["idx"]] = None
            continue

        order_date = o["date"]
        product = o["product"]
        min_days = o["min_days"]
        units_needed = o["units"]

        # find eligible batches
        eligible = []
        for bid, binfo in batch_info.items():
            if binfo["product"] != product:
                continue
            if binfo["units_left"] <= 0:
                continue
            # batch received on one day, usable from next day
            if binfo["received"] >= order_date:
                continue
            # check hold status on day of order
            on_hold = False
            if binfo["held_from"] is not None:
                if binfo["held_until"] is None:
                    if order_date >= binfo["held_from"]:
                        on_hold = True
                else:
                    if binfo["held_from"] <= order_date < binfo["held_until"]:
                        on_hold = True
            if on_hold:
                continue
            # check min_days
            if binfo["expires"] is not None:
                required_last_day = order_date + timedelta(days=min_days)
                if binfo["expires"] < required_last_day:
                    continue
            eligible.append(binfo)

        # sort eligible batches
        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["units_left"], b["order_idx"])
            else:
                return (0, b["expires"], b["units_left"], b["order_idx"])

        eligible.sort(key=sort_key)

        total_available = sum(b["units_left"] for b in eligible)

        if total_available < units_needed:
            results[o["idx"]] = []
            continue

        # try to find single batch with enough units
        single_batch = None
        for b in eligible:
            if b["units_left"] >= units_needed:
                single_batch = b
                break

        taken = []
        if single_batch is not None:
            single_batch["units_left"] -= units_needed
            taken.append({"id": single_batch["id"], "units": units_needed})
        else:
            remaining = units_needed
            for b in eligible:
                if remaining <= 0:
                    break
                take = min(b["units_left"], remaining)
                if take > 0:
                    b["units_left"] -= take
                    taken.append({"id": b["id"], "units": take})
                    remaining -= take

        results[o["idx"]] = taken

    # compute stock
    products = sorted(set(b["product"] for b in batches))
    stock = []
    for product in products:
        on_hand = 0
        expiring = 0
        expired = 0
        for bid, binfo in batch_info.items():
            if binfo["product"] != product:
                continue
            if binfo["received"] >= count_on:
                continue
            units = binfo["units_left"]
            if units <= 0:
                continue
            expires = binfo["expires"]
            if expires is not None and expires < count_on:
                expired += units
            else:
                on_hand += units
                if expires is not None:
                    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else count_on - timedelta(days=1)
                    if warn_days > 0 and count_on <= expires <= warn_end:
                        expiring += units
        stock.append({
            "product": product,
            "on_hand": on_hand,
            "expiring": expiring,
            "expired": expired,
        })

    return {"orders": results, "stock": stock}

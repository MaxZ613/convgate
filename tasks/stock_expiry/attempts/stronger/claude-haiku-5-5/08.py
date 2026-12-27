import datetime as _dt
import calendar as _cal


def _parse_day(s):
    return _dt.date(int(s[0:4]), int(s[5:7]), int(s[8:10]))


def _parse_expiry(s):
    if s is None:
        return None
    if len(s) == 7:
        y, m = int(s[0:4]), int(s[5:7])
        last = _cal.monthrange(y, m)[1]
        return _dt.date(y, m, last)
    return _parse_day(s)


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _parse_day(data["count_on"])
    warn_days = int(data["warn_days"])

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "id": b["id"],
            "product": b["product"],
            "received": _parse_day(b["received"]),
            "left": int(b["units"]),
            "expires": _parse_expiry(b["expires"]),
            "held_from": _parse_day(b["held_from"]) if b.get("held_from") is not None else None,
            "held_until": _parse_day(b["held_until"]) if b.get("held_until") is not None else None,
            "idx": idx,
        })

    # Process orders in date order, stable with respect to input order.
    order_indices = sorted(range(len(orders_in)), key=lambda i: _parse_day(orders_in[i]["date"]))
    results = [None] * len(orders_in)

    def is_on_hold(b, day):
        if b["held_from"] is None:
            return False
        if day < b["held_from"]:
            return False
        if b["held_until"] is None:
            return True
        return day < b["held_until"]

    def sort_key(b):
        if b["expires"] is None:
            return (1, 0, b["left"], b["idx"])
        return (0, b["expires"].toordinal(), b["left"], b["idx"])

    for oi in order_indices:
        o = orders_in[oi]
        day = _parse_day(o["date"])
        product = o["product"]
        need = int(o["units"])
        min_days = int(o["min_days"])

        eligible = []
        for b in batches:
            if b["product"] != product:
                continue
            if b["received"] >= day:
                continue
            if b["left"] <= 0:
                continue
            if is_on_hold(b, day):
                continue
            if b["expires"] is not None:
                if (b["expires"] - day).days < min_days:
                    continue
            eligible.append(b)

        eligible.sort(key=sort_key)

        total = sum(b["left"] for b in eligible)
        if need > total:
            results[oi] = []
            continue

        # Single batch that can cover the whole order.
        single = None
        for b in eligible:
            if b["left"] >= need:
                single = b
                break

        taken = []
        if single is not None:
            single["left"] -= need
            taken.append({"id": single["id"], "units": need})
        else:
            remaining = need
            for b in eligible:
                if remaining <= 0:
                    break
                use = min(b["left"], remaining)
                if use > 0:
                    b["left"] -= use
                    remaining -= use
                    taken.append({"id": b["id"], "units": use})
        results[oi] = taken

    # Stock count.
    products = sorted({b["product"] for b in batches})
    stock_map = {p: {"product": p, "on_hand": 0, "expiring": 0, "expired": 0} for p in products}

    # Expiring window: count_on through count_on + warn_days - 1.
    from datetime import timedelta
    window_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None

    for b in batches:
        # Only batches received before count_on contribute to the count.
        if b["received"] >= count_on:
            continue
        left = b["left"]
        if left <= 0:
            continue
        # Recompute remaining units as of the count: orders dated before count_on
        # have already been applied above; orders dated >= count_on were not
        # processed in the loop because we need to exclude them.
        s = stock_map[b["product"]]
        if b["expires"] is not None and b["expires"] < count_on:
            s["expired"] += left
            continue
        s["on_hand"] += left
        if b["expires"] is not None and window_end is not None:
            if count_on <= b["expires"] <= window_end:
                s["expiring"] += left

    stock = [stock_map[p] for p in products]
    return {"orders": results, "stock": stock}

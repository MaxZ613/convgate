import datetime as _dt
import calendar as _cal


def _parse_day(s):
    return _dt.date.fromisoformat(s)


def _parse_expiry(s):
    if s is None:
        return None
    if len(s) == 7:
        y, m = int(s[:4]), int(s[5:7])
        last = _cal.monthrange(y, m)[1]
        return _dt.date(y, m, last)
    return _dt.date.fromisoformat(s)


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _parse_day(data["count_on"])
    warn_days = int(data["warn_days"])

    # Build batch state
    batches = []
    for idx, b in enumerate(batches_in):
        received = _parse_day(b["received"])
        expires = _parse_expiry(b.get("expires"))
        held_from = _parse_day(b["held_from"]) if b.get("held_from") else None
        held_until = _parse_day(b["held_until"]) if b.get("held_until") else None
        batches.append({
            "id": b["id"],
            "product": b["product"],
            "received": received,
            "units": int(b["units"]),
            "left": int(b["units"]),
            "expires": expires,
            "held_from": held_from,
            "held_until": held_until,
            "idx": idx,
        })

    def is_held(bt, day):
        if bt["held_from"] is None:
            return False
        if day < bt["held_from"]:
            return False
        if bt["held_until"] is None:
            return True
        return day < bt["held_until"]

    # Sort orders by date, stable on input order
    order_positions = list(range(len(orders_in)))
    order_positions.sort(key=lambda i: (_parse_day(orders_in[i]["date"]), i))

    results = [None] * len(orders_in)

    for oi in order_positions:
        o = orders_in[oi]
        odate = _parse_day(o["date"])
        if odate >= count_on:
            continue  # not handled
        need = int(o["units"])
        min_days = int(o["min_days"])
        product = o["product"]

        eligible = []
        for bt in batches:
            if bt["product"] != product:
                continue
            if bt["received"] >= odate:
                # must have arrived before the order day (usable from next day on)
                continue
            if bt["left"] <= 0:
                continue
            if is_held(bt, odate):
                continue
            if bt["expires"] is not None:
                if (bt["expires"] - odate).days < min_days:
                    continue
            eligible.append(bt)

        total = sum(bt["left"] for bt in eligible)
        if total < need:
            results[oi] = []
            continue

        def sort_key(bt):
            if bt["expires"] is None:
                return (1, _dt.date.max, bt["left"], bt["idx"])
            return (0, bt["expires"], bt["left"], bt["idx"])

        eligible.sort(key=sort_key)

        taken = []
        single = None
        for bt in eligible:
            if bt["left"] >= need:
                single = bt
                break
        if single is not None:
            single["left"] -= need
            taken.append({"id": single["id"], "units": need})
        else:
            remaining = need
            for bt in eligible:
                if remaining == 0:
                    break
                use = min(bt["left"], remaining)
                if use > 0:
                    bt["left"] -= use
                    remaining -= use
                    taken.append({"id": bt["id"], "units": use})
        results[oi] = taken

    # Stock count
    products = sorted({bt["product"] for bt in batches})
    stock = {p: {"product": p, "on_hand": 0, "expiring": 0, "expired": 0} for p in products}
    warn_end = count_on + _dt.timedelta(days=warn_days - 1) if warn_days > 0 else None

    for bt in batches:
        if bt["received"] >= count_on:
            continue
        left = bt["left"]
        if left <= 0:
            continue
        s = stock[bt["product"]]
        if bt["expires"] is not None and bt["expires"] < count_on:
            s["expired"] += left
            continue
        s["on_hand"] += left
        if (bt["expires"] is not None and warn_end is not None
                and count_on <= bt["expires"] <= warn_end):
            s["expiring"] += left

    out_orders = []
    for i in range(len(orders_in)):
        out_orders.append(results[i])
    return {"orders": out_orders, "stock": [stock[p] for p in products]}

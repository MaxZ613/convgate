import datetime as _dt
import calendar as _cal


def _parse_date(s):
    y, m, d = s.split("-")
    return _dt.date(int(y), int(m), int(d))


def _parse_expiry(s):
    if s is None:
        return None
    parts = s.split("-")
    if len(parts) == 2:
        y, m = int(parts[0]), int(parts[1])
        last = _cal.monthrange(y, m)[1]
        return _dt.date(y, m, last)
    return _parse_date(s)


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _parse_date(data["count_on"])
    warn_days = int(data["warn_days"])

    INF = _dt.date.max

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": _parse_date(b["received"]),
            "units": int(b["units"]),
            "orig_units": int(b["units"]),
            "expires": _parse_expiry(b.get("expires")),
            "held_from": _parse_date(b["held_from"]) if b.get("held_from") else None,
            "held_until": _parse_date(b["held_until"]) if b.get("held_until") else None,
        })

    def is_held(bt, day):
        hf = bt["held_from"]
        if hf is None:
            return False
        if day < hf:
            return False
        hu = bt["held_until"]
        if hu is None:
            return True
        return day < hu

    def sort_key(bt):
        exp = bt["expires"] if bt["expires"] is not None else INF
        return (exp, bt["units"], bt["idx"])

    # Process orders in date order, stable on original index.
    order_indices = sorted(range(len(orders_in)), key=lambda i: (_parse_date(orders_in[i]["date"]), i))
    results = [None] * len(orders_in)

    for oi in order_indices:
        o = orders_in[oi]
        odate = _parse_date(o["date"])
        need = int(o["units"])
        min_days = int(o["min_days"])
        product = o["product"]

        cands = []
        for bt in batches:
            if bt["product"] != product:
                continue
            if bt["units"] <= 0:
                continue
            if bt["received"] >= odate:
                # must have arrived strictly before order day
                continue
            if is_held(bt, odate):
                continue
            if bt["expires"] is not None:
                if (bt["expires"] - odate).days < min_days:
                    continue
            cands.append(bt)

        cands.sort(key=sort_key)

        total = sum(bt["units"] for bt in cands)
        if need > total:
            results[oi] = []
            continue

        # single batch that covers the whole order
        single = None
        for bt in cands:
            if bt["units"] >= need:
                single = bt
                break

        taken = []
        if single is not None:
            single["units"] -= need
            taken.append({"id": single["id"], "units": need})
        else:
            remaining = need
            for bt in cands:
                if remaining <= 0:
                    break
                t = min(bt["units"], remaining)
                if t > 0:
                    bt["units"] -= t
                    remaining -= t
                    taken.append({"id": bt["id"], "units": t})
        results[oi] = taken

    # Stock count
    stock_map = {}
    for bt in batches:
        p = bt["product"]
        if p not in stock_map:
            stock_map[p] = {"on_hand": 0, "expiring": 0, "expired": 0}
        s = stock_map[p]
        # Only batches received before count_on contribute to the count.
        if bt["received"] >= count_on:
            continue
        units_left = bt["units"]
        if units_left <= 0:
            continue
        exp = bt["expires"]
        if exp is not None and exp < count_on:
            s["expired"] += units_left
            continue
        s["on_hand"] += units_left
        if exp is not None:
            # expiring if exp is within the warn_days days starting at count_on
            last_warn = count_on + _dt.timedelta(days=warn_days - 1)
            if warn_days > 0 and count_on <= exp <= last_warn:
                s["expiring"] += units_left

    stock = []
    for p in sorted(stock_map.keys()):
        s = stock_map[p]
        stock.append({
            "product": p,
            "on_hand": s["on_hand"],
            "expiring": s["expiring"],
            "expired": s["expired"],
        })

    return {"orders": results, "stock": stock}

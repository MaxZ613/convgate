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

    INF_KEY = _dt.date(9999, 12, 31)

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": _parse_date(b["received"]),
            "units": int(b["units"]),
            "left": int(b["units"]),
            "expires": _parse_expiry(b.get("expires")),
            "held_from": _parse_date(b["held_from"]) if b.get("held_from") else None,
            "held_until": _parse_date(b["held_until"]) if b.get("held_until") else None,
        })

    def on_hold(bt, day):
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
        exp = bt["expires"] if bt["expires"] is not None else INF_KEY
        return (exp, bt["left"], bt["idx"])

    # Process orders in date order, stable by input index
    order_indices = sorted(range(len(orders_in)), key=lambda i: (_parse_date(orders_in[i]["date"]), i))
    results = [None] * len(orders_in)

    for oi in order_indices:
        o = orders_in[oi]
        odate = _parse_date(o["date"])
        need = int(o["units"])
        min_days = int(o["min_days"])
        product = o["product"]

        # Only handle orders strictly before the count day
        if odate >= count_on:
            results[oi] = None
            continue

        cands = []
        for bt in batches:
            if bt["product"] != product:
                continue
            if bt["received"] >= odate:
                continue
            if bt["left"] <= 0:
                continue
            if on_hold(bt, odate):
                continue
            if bt["expires"] is not None:
                if (bt["expires"] - odate).days < min_days:
                    continue
            cands.append(bt)

        total = sum(bt["left"] for bt in cands)
        if total < need:
            results[oi] = []
            continue

        cands.sort(key=sort_key)

        single = None
        for bt in cands:
            if bt["left"] >= need:
                single = bt
                break

        taken = []
        if single is not None:
            single["left"] -= need
            taken.append({"id": single["id"], "units": need})
        else:
            remaining = need
            for bt in cands:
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
    stock_map = {p: {"on_hand": 0, "expiring": 0, "expired": 0} for p in products}
    warn_end = count_on + _dt.timedelta(days=warn_days - 1) if warn_days > 0 else None

    for bt in batches:
        if bt["received"] >= count_on:
            continue
        if bt["left"] <= 0:
            continue
        s = stock_map[bt["product"]]
        exp = bt["expires"]
        if exp is not None and exp < count_on:
            s["expired"] += bt["left"]
            continue
        s["on_hand"] += bt["left"]
        if exp is not None and warn_days > 0 and count_on <= exp <= warn_end:
            s["expiring"] += bt["left"]

    stock = []
    for p in products:
        s = stock_map[p]
        stock.append({
            "product": p,
            "on_hand": s["on_hand"],
            "expiring": s["expiring"],
            "expired": s["expired"],
        })

    return {"orders": results, "stock": stock}

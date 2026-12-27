from datetime import date, timedelta


def _parse_expiry(s):
    if s is None:
        return None
    parts = s.split("-")
    y = int(parts[0])
    m = int(parts[1])
    if len(parts) == 2:
        # last day of month
        if m == 12:
            nxt = date(y + 1, 1, 1)
        else:
            nxt = date(y, m + 1, 1)
        return nxt - timedelta(days=1)
    return date(y, m, int(parts[2]))


def _parse_day(s):
    parts = s.split("-")
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _parse_day(data["count_on"])
    warn_days = data["warn_days"]

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": _parse_day(b["received"]),
            "units": b["units"],
            "last": _parse_expiry(b["expires"]),
            "held_from": _parse_day(b["held_from"]) if b.get("held_from") else None,
            "held_until": _parse_day(b["held_until"]) if b.get("held_until") else None,
        })

    # Process orders in date order, stable on listed index
    order_indices = sorted(range(len(orders_in)), key=lambda i: (_parse_day(orders_in[i]["date"]), i))
    results = [None] * len(orders_in)

    def on_hold(b, day):
        if b["held_from"] is None:
            return False
        if day < b["held_from"]:
            return False
        if b["held_until"] is None:
            return True
        return day < b["held_until"]

    for oi in order_indices:
        o = orders_in[oi]
        if _parse_day(o["date"]) >= count_on:
            results[oi] = None
            continue
        day = _parse_day(o["date"])
        min_days = o["min_days"]
        need = o["units"]
        product = o["product"]

        cands = []
        for b in batches:
            if b["product"] != product:
                continue
            if b["units"] <= 0:
                continue
            if b["received"] >= day or b["received"] > day:
                # must have arrived before the order day
                if b["received"] >= day:
                    continue
            if on_hold(b, day):
                continue
            if b["last"] is not None:
                if (b["last"] - day).days < min_days:
                    continue
            cands.append(b)

        total = sum(b["units"] for b in cands)
        if total < need:
            results[oi] = []
            continue

        def sort_key(b):
            if b["last"] is None:
                return (1, date.max, b["units"], b["idx"])
            return (0, b["last"], b["units"], b["idx"])

        cands.sort(key=sort_key)

        single = None
        for b in cands:
            if b["units"] >= need:
                single = b
                break

        taken = []
        if single is not None:
            single["units"] -= need
            taken.append({"id": single["id"], "units": need})
        else:
            remaining = need
            for b in cands:
                if remaining == 0:
                    break
                t = min(b["units"], remaining)
                if t > 0:
                    b["units"] -= t
                    remaining -= t
                    taken.append({"id": b["id"], "units": t})
        results[oi] = taken

    # Stock count
    products = sorted({b["product"] for b in batches})
    stock_map = {p: {"on_hand": 0, "expiring": 0, "expired": 0} for p in products}
    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None

    for b in batches:
        if b["received"] >= count_on:
            continue
        u = b["units"]
        if u <= 0:
            continue
        s = stock_map[b["product"]]
        if b["last"] is not None and b["last"] < count_on:
            s["expired"] += u
            continue
        s["on_hand"] += u
        if b["last"] is not None and warn_days > 0 and count_on <= b["last"] <= warn_end:
            s["expiring"] += u

    stock = []
    for p in products:
        s = stock_map[p]
        stock.append({"product": p, "on_hand": s["on_hand"],
                      "expiring": s["expiring"], "expired": s["expired"]})

    return {"orders": results, "stock": stock}

import datetime as _dt


def _parse_date(s):
    return _dt.date.fromisoformat(s)


def _parse_expiry(s):
    if s is None:
        return None
    if len(s) == 7:
        y, m = int(s[:4]), int(s[5:7])
        if m == 12:
            nxt = _dt.date(y + 1, 1, 1)
        else:
            nxt = _dt.date(y, m + 1, 1)
        return nxt - _dt.timedelta(days=1)
    return _dt.date.fromisoformat(s)


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _parse_date(data["count_on"])
    warn_days = int(data["warn_days"])

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": _parse_date(b["received"]),
            "units": int(b["units"]),
            "last": _parse_expiry(b["expires"]),
            "held_from": _parse_date(b["held_from"]) if b.get("held_from") else None,
            "held_until": _parse_date(b["held_until"]) if b.get("held_until") else None,
        })

    # Order handling: sort by date, stable on input index.
    order_indices = sorted(range(len(orders_in)), key=lambda i: (_parse_date(orders_in[i]["date"]), i))
    results = [None] * len(orders_in)

    def is_held(b, day):
        hf = b["held_from"]
        if hf is None:
            return False
        if day < hf:
            return False
        hu = b["held_until"]
        if hu is None:
            return True
        return day < hu

    def arrived(b, day):
        return b["received"] < day

    def eligible(b, order_date, min_days, product):
        if b["product"] != product:
            return False
        if b["units"] <= 0:
            return False
        if not arrived(b, order_date):
            return False
        if is_held(b, order_date):
            return False
        if b["last"] is not None:
            if (b["last"] - order_date).days < min_days:
                return False
        return True

    def seq_key(b):
        if b["last"] is None:
            return (1, _dt.date.max, b["units"], b["idx"])
        return (0, b["last"], b["units"], b["idx"])

    for oi in order_indices:
        o = orders_in[oi]
        product = o["product"]
        date = _parse_date(o["date"])
        need = int(o["units"])
        min_days = int(o["min_days"])

        cands = [b for b in batches if eligible(b, date, min_days, product)]
        cands.sort(key=seq_key)
        total = sum(b["units"] for b in cands)
        if need > total:
            results[oi] = []
            continue

        # single batch that can cover the whole order
        chosen = None
        for b in cands:
            if b["units"] >= need:
                chosen = b
                break
        if chosen is not None:
            chosen["units"] -= need
            results[oi] = [{"id": chosen["id"], "units": need}]
            continue

        remaining = need
        taken = []
        for b in cands:
            if remaining <= 0:
                break
            t = min(b["units"], remaining)
            if t > 0:
                b["units"] -= t
                remaining -= t
                taken.append({"id": b["id"], "units": t})
        results[oi] = taken

    # Stock count: batches received before count_on, considering orders dated before count_on
    # (already applied above only for orders dated before count_on; orders dated >= count_on
    # must not be handled at all).
    # Re-compute: we must exclude effects of orders dated >= count_on. Since handling is by date
    # in order, orders dated before count_on are processed first; those with date >= count_on
    # were processed after and would have mutated stock. To be exact, we recompute the stock
    # state cleanly by replaying only orders dated before count_on.
    # Rebuild batch state:
    for b in batches:
        b["units"] = int(batches_in[b["idx"]]["units"])

    for oi in order_indices:
        o = orders_in[oi]
        date = _parse_date(o["date"])
        if date >= count_on:
            results[oi] = None
            continue
        if results[oi] is None:
            continue
        product = o["product"]
        min_days = int(o["min_days"])
        if results[oi] == []:
            continue
        for t in results[oi]:
            for b in batches:
                if b["id"] == t["id"]:
                    b["units"] -= t["units"]
                    break

    stock = {}
    for b in batches:
        p = b["product"]
        if p not in stock:
            stock[p] = {"product": p, "on_hand": 0, "expiring": 0, "expired": 0}
        if not arrived(b, count_on):
            continue
        u = b["units"]
        if u <= 0:
            continue
        if b["last"] is not None and b["last"] < count_on:
            stock[p]["expired"] += u
            continue
        stock[p]["on_hand"] += u
        if b["last"] is not None and (b["last"] - count_on).days < warn_days:
            stock[p]["expiring"] += u

    stock_list = [stock[p] for p in sorted(stock.keys())]
    return {"orders": results, "stock": stock_list}

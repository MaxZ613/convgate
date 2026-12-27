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
    warn_days = data["warn_days"]

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "id": b["id"],
            "product": b["product"],
            "received": _parse_day(b["received"]),
            "left": b["units"],
            "last": _parse_expiry(b["expires"]),
            "held_from": _parse_day(b["held_from"]) if b.get("held_from") else None,
            "held_until": _parse_day(b["held_until"]) if b.get("held_until") else None,
            "idx": idx,
        })

    # Order processing: stable sort by date, keeping listed order for ties.
    order_idx = sorted(range(len(orders_in)), key=lambda i: (_parse_day(orders_in[i]["date"]), i))
    results = [None] * len(orders_in)

    def on_hold(b, day):
        if b["held_from"] is None:
            return False
        if day < b["held_from"]:
            return False
        if b["held_until"] is None:
            return True
        return day < b["held_until"]

    for oi in order_idx:
        o = orders_in[oi]
        day = _parse_day(o["date"])
        need = o["units"]
        min_days = o["min_days"]
        prod = o["product"]

        cands = []
        for b in batches:
            if b["product"] != prod:
                continue
            if b["received"] >= day:
                continue
            if b["left"] <= 0:
                continue
            if on_hold(b, day):
                continue
            if b["last"] is not None:
                if (b["last"] - day).days < min_days:
                    continue
            cands.append(b)

        total = sum(b["left"] for b in cands)
        if total < need:
            results[oi] = []
            continue

        def seq_key(b):
            if b["last"] is None:
                return (1, _dt.date.max, b["left"], b["idx"])
            return (0, b["last"], b["left"], b["idx"])

        cands.sort(key=seq_key)

        single = None
        for b in cands:
            if b["left"] >= need:
                single = b
                break

        taken = []
        if single is not None:
            single["left"] -= need
            taken.append({"id": single["id"], "units": need})
        else:
            remaining = need
            for b in cands:
                if remaining == 0:
                    break
                t = min(b["left"], remaining)
                if t > 0:
                    b["left"] -= t
                    remaining -= t
                    taken.append({"id": b["id"], "units": t})
        results[oi] = taken

    # Stock count.
    products = sorted({b["product"] for b in batches_in})
    stock = {p: {"product": p, "on_hand": 0, "expiring": 0, "expired": 0} for p in products}

    from datetime import timedelta
    warn_end = count_on + timedelta(days=warn_days - 1) if warn_days > 0 else None

    for b in batches:
        if b["received"] >= count_on:
            continue
        s = stock[b["product"]]
        left = b["left"]
        if left <= 0:
            continue
        if b["last"] is not None and b["last"] < count_on:
            s["expired"] += left
            continue
        s["on_hand"] += left
        if b["last"] is not None and warn_end is not None and count_on <= b["last"] <= warn_end:
            s["expiring"] += left

    return {
        "orders": results,
        "stock": [stock[p] for p in products],
    }

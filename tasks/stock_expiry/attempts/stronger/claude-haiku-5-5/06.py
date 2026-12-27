import calendar
from datetime import date, timedelta


def _parse_expiry(s):
    if s is None:
        return None
    if len(s) == 7:
        y, m = int(s[:4]), int(s[5:7])
        last = calendar.monthrange(y, m)[1]
        return date(y, m, last)
    return date.fromisoformat(s)


def _d(s):
    return date.fromisoformat(s)


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _d(data["count_on"])
    warn_days = data["warn_days"]

    batches = []
    for idx, b in enumerate(batches_in):
        batches.append({
            "idx": idx,
            "id": b["id"],
            "product": b["product"],
            "received": _d(b["received"]),
            "left": b["units"],
            "expires": _parse_expiry(b["expires"]),
            "held_from": _d(b["held_from"]) if b.get("held_from") else None,
            "held_until": _d(b["held_until"]) if b.get("held_until") else None,
        })

    order_results = [None] * len(orders_in)
    # Process orders by date, stable within the same date
    order_seq = sorted(range(len(orders_in)), key=lambda i: (_d(orders_in[i]["date"]), i))

    def is_held(b, day):
        if b["held_from"] is None:
            return False
        if day < b["held_from"]:
            return False
        if b["held_until"] is None:
            return True
        return day < b["held_until"]

    for oi in order_seq:
        o = orders_in[oi]
        odate = _d(o["date"])
        need = o["units"]
        min_days = o["min_days"]
        product = o["product"]

        cands = []
        for b in batches:
            if b["product"] != product:
                continue
            if b["left"] <= 0:
                continue
            if b["received"] >= odate.__class__(odate.year, odate.month, odate.day) and not (b["received"] < odate):
                # received must be strictly before the order day
                continue
            if b["received"] >= odate:
                continue
            if is_held(b, odate):
                continue
            if b["expires"] is not None:
                if b["expires"] < odate + timedelta(days=min_days):
                    continue
            cands.append(b)

        total = sum(b["left"] for b in cands)
        if need > total:
            order_results[oi] = []
            continue

        def sort_key(b):
            if b["expires"] is None:
                return (1, date.max, b["left"], b["idx"])
            return (0, b["expires"], b["left"], b["idx"])

        cands.sort(key=sort_key)

        # Single batch with enough units: first in sequence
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
        order_results[oi] = taken

    # Stock count
    stock = {}
    for b in batches:
        p = b["product"]
        if p not in stock:
            stock[p] = {"on_hand": 0, "expiring": 0, "expired": 0}
    for b in batches:
        if b["received"] >= count_on:
            continue
        p = b["product"]
        left = b["left"]
        if left <= 0:
            continue
        exp = b["expires"]
        if exp is not None and exp < count_on:
            stock[p]["expired"] += left
            continue
        stock[p]["on_hand"] += left
        if exp is not None and count_on <= exp <= count_on + timedelta(days=warn_days - 1) if warn_days > 0 else False:
            stock[p]["expiring"] += left

    stock_list = []
    for p in sorted(stock.keys()):
        stock_list.append({
            "product": p,
            "on_hand": stock[p]["on_hand"],
            "expiring": stock[p]["expiring"],
            "expired": stock[p]["expired"],
        })

    return {"orders": order_results, "stock": stock_list}

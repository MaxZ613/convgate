import calendar
from datetime import date, timedelta


def _parse_expiry(s):
    if s is None:
        return None
    parts = s.split("-")
    y = int(parts[0])
    m = int(parts[1])
    if len(parts) == 2:
        d = calendar.monthrange(y, m)[1]
    else:
        d = int(parts[2])
    return date(y, m, d)


def _parse_day(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def solve(data):
    batches_in = data.get("batches", [])
    orders_in = data.get("orders", [])
    count_on = _parse_day(data["count_on"])
    warn_days = data["warn_days"]

    # Build batch state
    batches = []
    for idx, b in enumerate(batches_in):
        last = _parse_expiry(b["expires"])
        received = _parse_day(b["received"])
        hold_from = _parse_day(b["held_from"]) if b["held_from"] is not None else None
        hold_until = _parse_day(b["held_until"]) if b["held_until"] is not None else None
        batches.append({
            "id": b["id"],
            "product": b["product"],
            "received": received,
            "units": b["units"],
            "last": last,
            "hold_from": hold_from,
            "hold_until": hold_until,
            "order": idx,
        })

    # Process orders sorted by date, stable with respect to input order
    order_indices = sorted(range(len(orders_in)), key=lambda i: _parse_day(orders_in[i]["date"]))
    results = [None] * len(orders_in)

    for oi in order_indices:
        o = orders_in[oi]
        odate = _parse_day(o["date"])
        if odate >= count_on:
            continue  # not handled
        need = o["units"]
        min_days = o["min_days"]

        def usable(b):
            if b["product"] != o["product"]:
                return False
            if b["units"] <= 0:
                return False
            if odate < b["received"] + timedelta(days=1):
                return False
            if b["hold_from"] is not None:
                if odate >= b["hold_from"] and (b["hold_until"] is None or odate < b["hold_until"]):
                    return False
            if b["last"] is not None:
                if (b["last"] - odate).days < min_days:
                    return False
            return True

        cands = [b for b in batches if usable(b)]
        total = sum(b["units"] for b in cands)
        if total < need:
            results[oi] = []
            continue

        def seq_key(b):
            if b["last"] is None:
                return (1, date.max, b["units"], b["order"])
            return (0, b["last"], b["units"], b["order"])

        cands.sort(key=seq_key)

        # Single batch that fits entirely: first in sequence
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
    stock = {}
    for b in batches:
        p = b["product"]
        if p not in stock:
            stock[p] = {"on_hand": 0, "expiring": 0, "expired": 0}
        if b["received"] >= count_on:
            continue
        u = b["units"]
        if u <= 0:
            continue
        if b["last"] is not None and b["last"] < count_on:
            stock[p]["expired"] += u
            continue
        stock[p]["on_hand"] += u
        if b["last"] is not None and b["last"] < count_on + timedelta(days=warn_days):
            stock[p]["expiring"] += u

    stock_list = []
    for p in sorted(stock.keys()):
        stock_list.append({
            "product": p,
            "on_hand": stock[p]["on_hand"],
            "expiring": stock[p]["expiring"],
            "expired": stock[p]["expired"],
        })

    return {"orders": results, "stock": stock_list}

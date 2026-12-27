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

    # Process orders sorted by date, stable on listing order
    order_results = [None] * len(orders_in)
    order_seq = sorted(range(len(orders_in)), key=lambda i: (_parse_day(orders_in[i]["date"]), i))

    for oi in order_seq:
        o = orders_in[oi]
        day = _parse_day(o["date"])
        product = o["product"]
        need = int(o["units"])
        min_days = int(o["min_days"])

        def usable(bt):
            if bt["product"] != product:
                return False
            if bt["received"] >= day:
                return False
            if bt["left"] <= 0:
                return False
            if is_held(bt, day):
                return False
            if bt["expires"] is not None:
                if (bt["expires"] - day).days < min_days:
                    return False
            return True

        cands = [bt for bt in batches if usable(bt)]

        def sort_key(bt):
            if bt["expires"] is None:
                return (1, _dt.date.max, bt["left"], bt["idx"])
            return (0, bt["expires"], bt["left"], bt["idx"])

        cands.sort(key=sort_key)
        total = sum(bt["left"] for bt in cands)
        if total < need:
            order_results[oi] = []
            continue

        # Single batch fit: first in sequence with enough units
        single = None
        for bt in cands:
            if bt["left"] >= need:
                single = bt
                break
        if single is not None:
            single["left"] -= need
            order_results[oi] = [{"id": single["id"], "units": need}]
            continue

        # Spread across batches in sequence
        taken = []
        remaining = need
        for bt in cands:
            if remaining <= 0:
                break
            t = min(bt["left"], remaining)
            if t > 0:
                bt["left"] -= t
                remaining -= t
                taken.append({"id": bt["id"], "units": t})
        order_results[oi] = taken

    # Stock count
    products = sorted({b["product"] for b in batches_in})
    stock_map = {p: {"on_hand": 0, "expiring": 0, "expired": 0} for p in products}
    warn_end = count_on + _dt.timedelta(days=warn_days - 1) if warn_days > 0 else None

    for bt in batches:
        if bt["received"] >= count_on:
            continue
        units = bt["left"]
        if units <= 0:
            continue
        s = stock_map[bt["product"]]
        if bt["expires"] is not None and bt["expires"] < count_on:
            s["expired"] += units
            continue
        s["on_hand"] += units
        if bt["expires"] is not None and warn_end is not None:
            if count_on <= bt["expires"] <= warn_end:
                s["expiring"] += units

    stock = [
        {"product": p, "on_hand": stock_map[p]["on_hand"],
         "expiring": stock_map[p]["expiring"], "expired": stock_map[p]["expired"]}
        for p in products
    ]

    return {"orders": order_results, "stock": stock}

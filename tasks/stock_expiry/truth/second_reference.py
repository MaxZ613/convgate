"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Nothing is kept up to date: what is left of a batch is worked out each time from the list of withdrawals so far, and
batches are ranked by counting the ones that go before them.
"""
import json
from datetime import datetime, timedelta
from functools import lru_cache


@lru_cache(maxsize=None)
def _date(text):
    return datetime.strptime(text, "%Y-%m-%d")


def _dead_from(batch):
    """The first day on which the goods are no longer good, or None."""
    text = batch["expires"]
    if text is None:
        return None
    if text.count("-") == 2:
        return _date(text) + timedelta(days=1)
    return (_date(text + "-28") + timedelta(days=4)).replace(day=1)  # the first of the next month


def _allowed(batch, order):
    day, dead = _date(order["date"]), _dead_from(batch)
    if batch["product"] != order["product"] or not _date(batch["received"]) + timedelta(days=1) <= day:
        return False
    if batch["held_from"] is not None and _date(batch["held_from"]) <= day:
        if batch["held_until"] is None or _date(batch["held_until"]) > day:
            return False
    return dead is None or day + timedelta(days=order["min_days"]) < dead


def _before(a, b, left):
    """Does batch a = (place, batch) go before batch b?"""
    first, other = _dead_from(a[1]), _dead_from(b[1])
    if first != other:
        return other is None or (first is not None and first < other)
    if left(a[1]) != left(b[1]):
        return left(a[1]) < left(b[1])
    return a[0] < b[0]


def _picks(data, order, left):
    pool = [(place, batch) for place, batch in enumerate(data["batches"]) if _allowed(batch, order) and left(batch)]
    ranked = {sum(_before(other, one, left) for other in pool): one[1] for one in pool}
    line = [ranked[rank] for rank in range(len(pool))]
    whole = [batch for batch in line if left(batch) >= order["units"]]
    if whole:
        return [{"id": whole[0]["id"], "units": order["units"]}]
    picks = []
    for batch in line:
        open_units = order["units"] - sum(pick["units"] for pick in picks)
        if open_units:
            picks.append({"id": batch["id"], "units": min(open_units, left(batch))})
    return picks if sum(pick["units"] for pick in picks) == order["units"] else []


def reference(data):
    count_on = _date(data["count_on"])
    results = {}

    def left(batch):
        gone = [pick["units"] for picks in results.values() for pick in picks if pick["id"] == batch["id"]]
        return batch["units"] - sum(gone)

    for day in sorted({order["date"] for order in data["orders"]}):
        for place, order in enumerate(data["orders"]):
            if order["date"] == day and _date(day) < count_on:
                results[place] = _picks(data, order, left)

    def total(product, wanted):
        return sum(left(batch) for batch in data["batches"]
                   if batch["product"] == product and _date(batch["received"]) < count_on and wanted(_dead_from(batch)))

    warned = [count_on + timedelta(days=n) for n in range(data["warn_days"])]
    return {
        "orders": [results.get(place) for place in range(len(data["orders"]))],
        "stock": [
            {
                "product": product,
                "on_hand": total(product, lambda dead: dead is None or dead > count_on),
                "expiring": total(product, lambda dead: dead is not None and dead - timedelta(days=1) in warned),
                "expired": total(product, lambda dead: dead is not None and dead <= count_on),
            }
            for product in sorted({batch["product"] for batch in data["batches"]})
        ],
    }


def check(data, output):
    """Why `output` is wrong, or None. As JSON text, 1, 1.0 and true all differ."""
    try:
        same = json.dumps(output, sort_keys=True) == json.dumps(reference(data), sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        same = False
    return None if same else "not the expected answer"

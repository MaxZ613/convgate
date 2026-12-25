"""Works through one product after the other, compares dates as text and draws the batches from a heap."""

import heapq
from datetime import date, timedelta

LATEST = "9999-12-31"


def add_days(text, days):
    return (date.fromisoformat(text) + timedelta(days)).isoformat()


def end_of_month(month):
    # Day 28 plus four days is always in the next month.
    later = date.fromisoformat(month + "-28") + timedelta(4)
    return (later - timedelta(later.day)).isoformat()


def serve(batches, left, order):
    """What the order is taken from; takes it off `left`."""
    today, wanted = order["date"], order["units"]
    must_keep = add_days(today, order["min_days"])
    heap = []
    for place, (batch, last) in enumerate(batches):
        if batch["received"] >= today or last < must_keep or not left[place]:
            continue
        if batch["held_from"] is not None and batch["held_from"] <= today < (batch["held_until"] or LATEST):
            continue
        heap.append((last, left[place], place))
    if sum(units for _, units, _ in heap) < wanted:
        return []

    large_enough = [entry for entry in heap if entry[1] >= wanted]
    if large_enough:
        heap = [min(large_enough)]
    heapq.heapify(heap)
    taken = []
    while wanted:
        _, units, place = heapq.heappop(heap)
        units = min(units, wanted)
        wanted -= units
        left[place] -= units
        taken.append({"id": batches[place][0]["id"], "units": units})
    return taken


def solve(data):
    count_on = data["count_on"]
    warn_end = add_days(count_on, data["warn_days"])
    by_product = {}
    for batch in data["batches"]:
        last = batch["expires"] or LATEST
        if len(last) == 7:
            last = end_of_month(last)
        by_product.setdefault(batch["product"], []).append((batch, last))

    answers = [[] if order["date"] < count_on else None for order in data["orders"]]
    stock = []
    for product in sorted(by_product):
        batches = by_product[product]
        left = [batch["units"] for batch, _ in batches]
        numbers = [
            number
            for number, order in enumerate(data["orders"])
            if order["product"] == product and order["date"] < count_on
        ]
        for number in sorted(numbers, key=lambda n: (data["orders"][n]["date"], n)):
            answers[number] = serve(batches, left, data["orders"][number])

        total = expired = expiring = 0
        for (batch, last), units in zip(batches, left):
            if batch["received"] < count_on:
                total += units
                if last < count_on:
                    expired += units
                elif last < warn_end:
                    expiring += units
        stock.append({"product": product, "on_hand": total - expired, "expiring": expiring, "expired": expired})
    return {"orders": answers, "stock": stock}

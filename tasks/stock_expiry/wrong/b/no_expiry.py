"""Wrong: batches that don't expire are put first in the sequence."""

from calendar import monthrange
from datetime import date

FOREVER = 10**9


def day(text):
    return date.fromisoformat(text).toordinal()


def last_day(text):
    if text is None:
        return None
    if len(text) == 7:
        text += f"-{monthrange(int(text[:4]), int(text[5:]))[1]}"
    return day(text)


def solve(data):
    batches = data["batches"]
    count = day(data["count_on"])
    received = [day(batch["received"]) for batch in batches]
    last = [last_day(batch["expires"]) for batch in batches]
    left = [batch["units"] for batch in batches]
    hold = []
    for batch in batches:
        if batch["held_from"] is None:
            hold.append(range(0))
        else:
            hold.append(range(day(batch["held_from"]), day(batch["held_until"]) if batch["held_until"] else FOREVER))

    answers = [None] * len(data["orders"])
    for index in sorted(range(len(answers)), key=lambda i: data["orders"][i]["date"]):
        order = data["orders"][index]
        today = day(order["date"])
        if today >= count:
            break
        usable = [
            i
            for i, batch in enumerate(batches)
            if batch["product"] == order["product"]
            and received[i] < today
            and left[i] > 0
            and today not in hold[i]
            and (last[i] is None or last[i] >= today + order["min_days"])
        ]
        usable.sort(key=lambda i: (last[i] or 0, left[i], i))
        need = order["units"]
        taken = []
        if sum(left[i] for i in usable) >= need:
            whole = [i for i in usable if left[i] >= need]
            for i in whole[:1] or usable:
                units = min(need, left[i])
                if units == 0:
                    break
                left[i] -= units
                need -= units
                taken.append({"id": batches[i]["id"], "units": units})
        answers[index] = taken

    stock = {
        product: {"product": product, "on_hand": 0, "expiring": 0, "expired": 0}
        for product in sorted({batch["product"] for batch in batches})
    }
    for i, batch in enumerate(batches):
        if received[i] >= count:
            continue
        row = stock[batch["product"]]
        if last[i] is not None and last[i] < count:
            row["expired"] += left[i]
        else:
            row["on_hand"] += left[i]
            if last[i] is not None and last[i] < count + data["warn_days"]:
                row["expiring"] += left[i]
    return {"orders": answers, "stock": list(stock.values())}

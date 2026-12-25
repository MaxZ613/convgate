"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from calendar import monthrange
from datetime import date

NEVER = 10**9  # later than any day


def _day(text):
    return date.fromisoformat(text).toordinal()


def _last_day(expires):
    if expires is None:
        return NEVER
    if len(expires) == 7:
        year, month = int(expires[:4]), int(expires[5:])
        return date(year, month, monthrange(year, month)[1]).toordinal()
    return _day(expires)


def _on_hold(batch, day):
    if batch["held_from"] is None or day < _day(batch["held_from"]):
        return False
    return batch["held_until"] is None or day < _day(batch["held_until"])


def reference(data):
    batches = data["batches"]
    last = [_last_day(batch["expires"]) for batch in batches]
    received = [_day(batch["received"]) for batch in batches]
    left = [batch["units"] for batch in batches]
    count_on = _day(data["count_on"])

    entries = [None] * len(data["orders"])
    for number, order in sorted(enumerate(data["orders"]), key=lambda pair: pair[1]["date"]):
        day, units = _day(order["date"]), order["units"]
        if day >= count_on:
            continue
        usable = [
            i for i, batch in enumerate(batches)
            if batch["product"] == order["product"]
            and received[i] < day
            and left[i] > 0
            and last[i] - day >= order["min_days"]
            and not _on_hold(batch, day)
        ]
        usable.sort(key=lambda i: (last[i], left[i], i))
        single = [i for i in usable if left[i] >= units]
        entries[number] = []
        if sum(left[i] for i in usable) < units:
            continue
        for i in single[:1] or usable:
            taken = min(units, left[i])
            if taken:
                entries[number].append({"id": batches[i]["id"], "units": taken})
            left[i] -= taken
            units -= taken

    stock = {
        product: {"product": product, "on_hand": 0, "expiring": 0, "expired": 0}
        for product in sorted({batch["product"] for batch in batches})
    }
    for i, batch in enumerate(batches):
        row = stock[batch["product"]]
        if received[i] >= count_on:
            continue
        if last[i] < count_on:
            row["expired"] += left[i]
            continue
        row["on_hand"] += left[i]
        if last[i] < count_on + data["warn_days"]:
            row["expiring"] += left[i]
    return {"orders": entries, "stock": list(stock.values())}


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    return _difference(output, reference(data), "output")


def _difference(got, want, where):
    """The first place where two JSON values differ, or None. 1, 1.0 and true all differ."""
    if type(got) is not type(want):
        return f"{where}: {type(want).__name__} expected"
    if type(want) is dict:
        if got.keys() != want.keys():
            return f"{where}: not the keys {', '.join(want)}"
        pairs = [(got[key], want[key], f"{where}.{key}") for key in want]
    elif type(want) is list:
        if len(got) != len(want):
            return f"{where}: {len(want)} entries expected"
        pairs = [(a, b, f"{where}[{i}]") for i, (a, b) in enumerate(zip(got, want))]
    else:
        return None if got == want else f"{where}: not {want}"
    return next((reason for pair in pairs if (reason := _difference(*pair))), None)

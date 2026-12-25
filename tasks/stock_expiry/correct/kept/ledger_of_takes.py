"""Never changes a batch: every unit taken goes into a ledger, and what is left is worked out from it when needed."""

from collections import Counter
from datetime import datetime


def number_of(day):
    return datetime.strptime(day, "%Y-%m-%d").toordinal()


def final_day(printed):
    """The number of the last day, or None for goods that don't expire."""
    if printed is None:
        return None
    if len(printed) == 10:
        return number_of(printed)
    for day in ("31", "30", "29", "28"):
        try:
            return number_of(f"{printed}-{day}")
        except ValueError:
            continue


def is_held(batch, today):
    begin, release = batch["held_from"], batch["held_until"]
    if begin is None or today < number_of(begin):
        return False
    return release is None or today < number_of(release)


def solve(data):
    catalogue = {batch["id"]: batch for batch in data["batches"]}
    final = {name: final_day(batch["expires"]) for name, batch in catalogue.items()}
    arrived = {name: number_of(batch["received"]) for name, batch in catalogue.items()}
    count_on = number_of(data["count_on"])
    ledger = []  # (number of the order, id of the batch, units), in the order of the takes

    def units_left():
        left = Counter({name: batch["units"] for name, batch in catalogue.items()})
        for _, name, units in ledger:
            left[name] -= units
        return left

    handled = [
        (number_of(order["date"]), number)
        for number, order in enumerate(data["orders"])
        if number_of(order["date"]) < count_on
    ]
    for today, number in sorted(handled):
        order = data["orders"][number]
        left = units_left()
        dated, undated = [], []
        for name, batch in catalogue.items():
            if batch["product"] != order["product"] or arrived[name] >= today:
                continue
            if left[name] == 0 or is_held(batch, today):
                continue
            if final[name] is None:
                undated.append(name)
            elif final[name] - today >= order["min_days"]:
                dated.append(name)
        # Sorting is stable, so batches that are equal in both respects stay in the order of the input.
        sequence = sorted(dated, key=lambda name: (final[name], left[name])) + sorted(undated, key=left.get)

        missing = order["units"]
        single = next((name for name in sequence if left[name] >= missing), None)
        if single is not None:
            ledger.append((number, single, missing))
            continue
        draft = []
        for name in sequence:
            units = min(missing, left[name])
            draft.append((number, name, units))
            missing -= units
            if missing == 0:
                ledger.extend(draft)
                break

    answers = [None] * len(data["orders"])
    for _, number in handled:
        answers[number] = [{"id": name, "units": units} for n, name, units in ledger if n == number]

    totals = Counter()
    left = units_left()
    for name, batch in catalogue.items():
        if arrived[name] >= count_on:
            continue
        days = None if final[name] is None else final[name] - count_on
        kind = "expired" if days is not None and days < 0 else "on_hand"
        totals[batch["product"], kind] += left[name]
        if days is not None and 0 <= days < data["warn_days"]:
            totals[batch["product"], "expiring"] += left[name]
    return {
        "orders": answers,
        "stock": [
            {"product": product, **{kind: totals[product, kind] for kind in ("on_hand", "expiring", "expired")}}
            for product in sorted({batch["product"] for batch in data["batches"]})
        ],
    }

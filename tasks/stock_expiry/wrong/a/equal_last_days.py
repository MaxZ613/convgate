"""Wrong: batches with the same last day are used by their units on arrival."""
from collections import defaultdict
from datetime import date, timedelta

ONE_DAY = timedelta(days=1)


class Batch:
    def __init__(self, place, row):
        self.place, self.name, self.product, self.units = place, row["id"], row["product"], row["units"]
        self.left = self.units
        self.usable_from = date.fromisoformat(row["received"]) + ONE_DAY
        text = row["expires"]
        if text is None:
            self.last = None
        elif len(text) == 10:
            self.last = date.fromisoformat(text)
        else:
            year, month = map(int, text.split("-"))
            self.last = date(year + month // 12, month % 12 + 1, 1) - ONE_DAY
        self.held_from = row["held_from"] and date.fromisoformat(row["held_from"])
        self.held_until = row["held_until"] and date.fromisoformat(row["held_until"])

    def rank(self):
        return self.last is None, self.last or date.min, self.units, self.place

    def serves(self, day, min_days):
        held = self.held_from and self.held_from <= day and (not self.held_until or day < self.held_until)
        keeps = self.last is None or (self.last - day).days >= min_days
        return self.left and self.usable_from <= day and keeps and not held


def _take(batches, day, order):
    choice = [b for b in batches if b.serves(day, order["min_days"])]
    need = order["units"]
    if sum(b.left for b in choice) < need:
        return []
    for batch in choice:
        if batch.left >= need:
            choice = [batch]
            break
    used = []
    for batch in choice:
        part = min(need, batch.left)
        if part:
            batch.left -= part
            need -= part
            used.append({"id": batch.name, "units": part})
    return used


def solve(data):
    shelves = defaultdict(list)
    for place, row in enumerate(data["batches"]):
        shelves[row["product"]].append(Batch(place, row))
    for shelf in shelves.values():
        shelf.sort(key=Batch.rank)
    count_on = date.fromisoformat(data["count_on"])

    by_day = defaultdict(list)
    for place, order in enumerate(data["orders"]):
        by_day[date.fromisoformat(order["date"])].append((place, order))
    answers = [None] * len(data["orders"])
    for day in sorted(by_day):
        if day < count_on:
            for place, order in by_day[day]:
                answers[place] = _take(shelves.get(order["product"], []), day, order)

    stock = []
    for product in sorted(shelves):
        present = [b for b in shelves[product] if b.usable_from <= count_on]
        expired = sum(b.left for b in present if b.last and b.last < count_on)
        soon = [b for b in present if b.last and 0 <= (b.last - count_on).days < data["warn_days"]]
        stock.append({
            "product": product,
            "on_hand": sum(b.left for b in present) - expired,
            "expiring": sum(b.left for b in soon),
            "expired": expired,
        })
    return {"orders": answers, "stock": stock}

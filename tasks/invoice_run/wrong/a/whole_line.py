"""Wrong: it gives each tier's discount only to the part of the volume that lies in that tier."""
from collections import Counter, defaultdict
from fractions import Fraction
from math import floor


def away_from_zero(x):
    return floor(x + Fraction(1, 2)) if x >= 0 else -floor(-x + Fraction(1, 2))


def volume_discount(before, line, tiers):
    """The discount of a line when `before` units of its product come ahead of it on the invoice."""
    after = before + line["quantity"]
    discount = low = 0
    for tier in tiers:
        high = after if tier["up_to"] is None else min(after, tier["up_to"])
        units = max(0, high - max(before, low))
        discount += units * line["unit_price"] * tier["discount"]
        low = high
    return round(Fraction(discount, 10000))


def settle(invoice, discount, data):
    volume = Counter()
    by_class = defaultdict(int)
    for line in invoice["lines"]:
        amount = line["quantity"] * line["unit_price"]
        if line["quantity"] > 0:
            amount -= volume_discount(volume[line["product"]], line, data["tiers"])
            volume[line["product"]] += line["quantity"]
        amount -= round(Fraction(amount * discount, 10000))
        by_class[line["tax_class"]] += amount

    net = sum(by_class.values())
    top_up = 0
    if any(line["quantity"] > 0 for line in invoice["lines"]):
        top_up = max(0, data["minimum"]["amount"] - net)
    if top_up:
        by_class[data["minimum"]["tax_class"]] += top_up
        net += top_up

    taxes = [[c, away_from_zero(Fraction(by_class[c] * data["tax_rates"][c], 10000))] for c in sorted(by_class)]
    return {"id": invoice["id"], "top_up": top_up, "net": net, "taxes": taxes,
            "total": net + sum(tax for _, tax in taxes)}


def solve(data):
    invoices = defaultdict(list)
    for invoice in sorted(data["invoices"], key=lambda i: i["issued"], reverse=True):
        invoices[invoice["customer"]].append(invoice)
    return [settle(i, c["discount"], data) for c in data["customers"] for i in invoices[c["id"]]]

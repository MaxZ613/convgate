"""Wrong: it leaves out tax classes whose tax is 0."""
from collections import Counter, defaultdict
from fractions import Fraction
from math import floor


def away_from_zero(x):
    return floor(x + Fraction(1, 2)) if x >= 0 else -floor(-x + Fraction(1, 2))


def settle(invoice, discount, data):
    volume = Counter()
    for line in invoice["lines"]:
        volume[line["product"]] += max(line["quantity"], 0)

    by_class = defaultdict(int)
    for line in invoice["lines"]:
        amount = line["quantity"] * line["unit_price"]
        if line["quantity"] > 0:
            for tier in data["tiers"]:
                if tier["up_to"] is None or tier["up_to"] >= volume[line["product"]]:
                    amount -= round(Fraction(amount * tier["discount"], 10000))
                    break
        amount -= round(Fraction(amount * discount, 10000))
        by_class[line["tax_class"]] += amount

    net = sum(by_class.values())
    top_up = 0
    if any(line["quantity"] > 0 for line in invoice["lines"]):
        top_up = max(0, data["minimum"]["amount"] - net)
    if top_up:
        by_class[data["minimum"]["tax_class"]] += top_up
        net += top_up

    taxes = []
    for c in sorted(by_class):
        tax = away_from_zero(Fraction(by_class[c] * data["tax_rates"][c], 10000))
        if tax:
            taxes.append([c, tax])
    return {"id": invoice["id"], "top_up": top_up, "net": net, "taxes": taxes,
            "total": net + sum(tax for _, tax in taxes)}


def solve(data):
    invoices = defaultdict(list)
    for invoice in sorted(data["invoices"], key=lambda i: i["issued"], reverse=True):
        invoices[invoice["customer"]].append(invoice)
    return [settle(i, c["discount"], data) for c in data["customers"] for i in invoices[c["id"]]]

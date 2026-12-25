"""Exact fractions, tiers looked up by bisection, invoices handed out to customers in one pass."""
import math
from bisect import bisect_left
from fractions import Fraction
from itertools import groupby


def round_away(value):
    rounded = math.floor(abs(value) + Fraction(1, 2))
    return -rounded if value < 0 else rounded


def solve(data):
    limits = [tier["up_to"] for tier in data["tiers"][:-1]]
    tier_rates = [Fraction(tier["discount"], 10000) for tier in data["tiers"]]
    tax_rates = {name: Fraction(rate, 10000) for name, rate in data["tax_rates"].items()}
    folders = {customer["id"]: [] for customer in data["customers"]}
    own_rates = {customer["id"]: Fraction(customer["discount"], 10000) for customer in data["customers"]}

    for invoice in data["invoices"]:
        own_rate = own_rates[invoice["customer"]]
        goods = [line for line in invoice["lines"] if line["quantity"] > 0]
        credits = [line for line in invoice["lines"] if line["quantity"] < 0]

        entries = [(line["tax_class"], line["quantity"] * line["unit_price"]) for line in credits]
        goods.sort(key=lambda line: line["product"])
        for _, group in groupby(goods, key=lambda line: line["product"]):
            group = list(group)
            rate = tier_rates[bisect_left(limits, sum(line["quantity"] for line in group))]
            for line in group:
                gross = line["quantity"] * line["unit_price"]
                entries.append((line["tax_class"], gross - round(gross * rate)))
        entries = [(name, amount - round(amount * own_rate)) for name, amount in entries]

        subtotal = sum(amount for _, amount in entries)
        missing = data["minimum"]["amount"] - subtotal
        top_up = missing if goods and missing > 0 else 0
        if top_up:
            entries.append((data["minimum"]["tax_class"], top_up))

        entries.sort()
        taxes = []
        for name, group in groupby(entries, key=lambda entry: entry[0]):
            taxes.append([name, round_away(sum(amount for _, amount in group) * tax_rates[name])])
        net = subtotal + top_up
        folders[invoice["customer"]].append((invoice["issued"], {
            "id": invoice["id"], "top_up": top_up, "net": net, "taxes": taxes,
            "total": net + sum(tax for _, tax in taxes)}))

    result = []
    for folder in folders.values():
        for issued in sorted({day for day, _ in folder}, reverse=True):
            result += [bill for day, bill in folder if day == issued]
    return result

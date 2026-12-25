"""Decimal amounts rounded with quantize, and a small class for the lines."""
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

CENT = Decimal(1)
WHOLE = Decimal(10000)


@dataclass
class Line:
    product: str
    quantity: int
    price: int
    tax_class: str

    @property
    def is_credit(self):
        return self.quantity < 0

    def net(self, volume_rate, customer_rate):
        gross = Decimal(self.quantity * self.price)
        first = (gross * volume_rate / WHOLE).quantize(CENT, rounding=ROUND_HALF_EVEN)
        second = ((gross - first) * customer_rate / WHOLE).quantize(CENT, rounding=ROUND_HALF_EVEN)
        return gross - first - second


def rate_for(volume, tiers):
    return next(t["discount"] for t in tiers if t["up_to"] is None or t["up_to"] >= volume)


def solve(data):
    position = {c["id"]: i for i, c in enumerate(data["customers"])}
    discount = {c["id"]: c["discount"] for c in data["customers"]}
    minimum = data["minimum"]

    def sort_key(invoice):
        return position[invoice["customer"]], -date.fromisoformat(invoice["issued"]).toordinal()

    output = []
    for invoice in sorted(data["invoices"], key=sort_key):
        lines = [Line(x["product"], x["quantity"], x["unit_price"], x["tax_class"]) for x in invoice["lines"]]
        volume = Counter()
        for line in lines:
            if not line.is_credit:
                volume[line.product] += line.quantity

        amounts = []
        for line in lines:
            volume_rate = 0 if line.is_credit else rate_for(volume[line.product], data["tiers"])
            amounts.append((line.tax_class, line.net(volume_rate, discount[invoice["customer"]])))

        subtotal = sum(amount for _, amount in amounts)
        top_up = Decimal(0)
        if subtotal < minimum["amount"] and not all(line.is_credit for line in lines):
            top_up = minimum["amount"] - subtotal
            amounts.append((minimum["tax_class"], top_up))

        taxes = []
        for name in sorted({name for name, _ in amounts}):
            taxable = sum(amount for other, amount in amounts if other == name)
            # ROUND_HALF_UP goes away from zero, also below zero.
            tax = (taxable * data["tax_rates"][name] / WHOLE).quantize(CENT, rounding=ROUND_HALF_UP)
            taxes.append([name, int(tax)])

        net = int(subtotal + top_up)
        output.append({"id": invoice["id"], "top_up": int(top_up), "net": net, "taxes": taxes,
                       "total": net + sum(tax for _, tax in taxes)})
    return output

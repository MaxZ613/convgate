"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

Amounts are exact decimals rounded by the decimal module. The run is one flat table of lines, worked through in passes,
instead of invoice by invoice.
"""
from bisect import bisect_left
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal
from itertools import groupby

EXACT = Context(prec=60)
CENT = Decimal(1)


def _part(amount, rate, rounding):
    # The decimal module's "half up" means away from zero for negative numbers too.
    return int(EXACT.multiply(Decimal(amount), Decimal(rate).scaleb(-4)).quantize(CENT, rounding=rounding))


def reference(data):
    place = {customer["id"]: n for n, customer in enumerate(data["customers"])}
    bounds = [tier["up_to"] for tier in data["tiers"][:-1]]
    table = []  # one [invoice number, tax class, net amount] per line, top-ups included later
    for number, invoice in enumerate(data["invoices"]):
        own = data["customers"][place[invoice["customer"]]]["discount"]
        for product, lines in groupby(sorted(invoice["lines"], key=lambda x: x["product"]), lambda x: x["product"]):
            lines = list(lines)
            tier = data["tiers"][bisect_left(bounds, sum(max(line["quantity"], 0) for line in lines))]
            for line in lines:
                amount = line["quantity"] * line["unit_price"]
                for rate in ([tier["discount"]] if line["quantity"] > 0 else []) + [own]:
                    amount -= _part(amount, rate, ROUND_HALF_EVEN)
                table.append([number, line["tax_class"], amount])

    top_ups = []
    for number, invoice in enumerate(data["invoices"]):
        missing = data["minimum"]["amount"] - sum(net for owner, _, net in table if owner == number)
        only_credits = max(line["quantity"] for line in invoice["lines"]) < 0
        top_ups.append(0 if only_credits else max(missing, 0))
        if top_ups[-1]:
            table.append([number, data["minimum"]["tax_class"], top_ups[-1]])

    found = []
    for number, invoice in enumerate(data["invoices"]):
        mine = [(tax_class, net) for owner, tax_class, net in table if owner == number]
        net, taxes = sum(amount for _, amount in mine), []
        for tax_class in sorted({tax_class for tax_class, _ in mine}):
            taxable = sum(amount for name, amount in mine if name == tax_class)
            taxes.append([tax_class, _part(taxable, data["tax_rates"][tax_class], ROUND_HALF_UP)])
        total = net + sum(tax for _, tax in taxes)
        row = {"id": invoice["id"], "top_up": top_ups[number], "net": net, "taxes": taxes, "total": total}
        day = int(invoice["issued"].replace("-", ""))
        found.append((place[invoice["customer"]], -day, number, row))
    return [row for *_, row in sorted(found, key=lambda entry: entry[:3])]


def _flat(value, path=()):
    """Every leaf and every container of a JSON value, with its type and where it is."""
    if isinstance(value, (list, dict)):
        yield path, type(value).__name__, len(value)
        for key, item in (value.items() if isinstance(value, dict) else enumerate(value)):
            yield from _flat(item, (*path, key))
    else:
        yield path, type(value).__name__, value


def check(data, output):
    """Why `output` is wrong, or None."""
    different = set(_flat(output)) ^ set(_flat(reference(data)))
    return f"{len(different)} parts differ" if different else None

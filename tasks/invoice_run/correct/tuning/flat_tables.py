"""Flattens the lines of all invoices into tables keyed by invoice, filled one after another in whole numbers."""


def part_half_even(amount, basis_points):
    quotient, rest = divmod(amount * basis_points, 10000)
    if rest > 5000 or (rest == 5000 and quotient % 2 == 1):
        quotient += 1
    return quotient


def part_half_away(amount, basis_points):
    size = (abs(amount) * basis_points + 5000) // 10000
    return size if amount >= 0 else -size


def solve(data):
    invoices = data["invoices"]
    lines = [(n, line) for n, invoice in enumerate(invoices) for line in invoice["lines"]]
    own_discount = {customer["id"]: customer["discount"] for customer in data["customers"]}

    volumes = {}
    for n, line in lines:
        if line["quantity"] > 0:
            key = n, line["product"]
            volumes[key] = volumes.get(key, 0) + line["quantity"]

    tier_of = {}
    for key, volume in volumes.items():
        below = [tier for tier in data["tiers"] if tier["up_to"] is not None and tier["up_to"] < volume]
        tier_of[key] = data["tiers"][len(below)]["discount"]

    taxable = {}
    subtotals = [0] * len(invoices)
    for n, line in lines:
        gross = line["quantity"] * line["unit_price"]
        volume_part = part_half_even(gross, tier_of[n, line["product"]]) if line["quantity"] > 0 else 0
        own_part = part_half_even(gross - volume_part, own_discount[invoices[n]["customer"]])
        net = gross - volume_part - own_part
        subtotals[n] += net
        taxable[n, line["tax_class"]] = taxable.get((n, line["tax_class"]), 0) + net

    top_ups = [0] * len(invoices)
    for n in {n for n, _ in volumes}:
        if subtotals[n] < data["minimum"]["amount"]:
            top_ups[n] = data["minimum"]["amount"] - subtotals[n]
            key = n, data["minimum"]["tax_class"]
            taxable[key] = taxable.get(key, 0) + top_ups[n]

    taxes = [[] for _ in invoices]
    for (n, name), amount in sorted(taxable.items()):
        taxes[n].append([name, part_half_away(amount, data["tax_rates"][name])])

    place = {customer["id"]: i for i, customer in enumerate(data["customers"])}
    order = sorted(range(len(invoices)), key=lambda n: invoices[n]["issued"], reverse=True)
    order.sort(key=lambda n: place[invoices[n]["customer"]])
    return [
        {"id": invoices[n]["id"], "top_up": top_ups[n], "net": subtotals[n] + top_ups[n], "taxes": taxes[n],
         "total": subtotals[n] + top_ups[n] + sum(tax for _, tax in taxes[n])}
        for n in order
    ]

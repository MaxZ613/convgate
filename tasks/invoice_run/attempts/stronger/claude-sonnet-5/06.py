from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    customer_discount = {c["id"]: c["discount"] for c in customers}
    customer_order = {c["id"]: i for i, c in enumerate(customers)}

    def tier_discount(volume):
        for t in tiers:
            if t["up_to"] is None or volume <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    def round_cents(x):
        return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))

    def round_tax(x):
        return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    results = []

    for inv in invoices:
        cust = inv["customer"]
        cdisc = customer_discount[cust]

        volumes = {}
        for line in inv["lines"]:
            if line["quantity"] > 0:
                volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]

        tax_totals = {}
        subtotal = 0

        for line in inv["lines"]:
            qty = line["quantity"]
            price = line["unit_price"]
            gross = qty * price
            tclass = line["tax_class"]
            product = line["product"]

            if qty < 0:
                vol_disc_amt = 0
            else:
                vol = volumes.get(product, 0)
                vdisc_bp = tier_discount(vol)
                raw = (Decimal(gross) * Decimal(vdisc_bp) / Decimal(10000))
                vol_disc_amt = round_cents(raw)

            remaining = gross - vol_disc_amt
            raw2 = (Decimal(remaining) * Decimal(cdisc) / Decimal(10000))
            cust_disc_amt = round_cents(raw2)

            net_int = remaining - cust_disc_amt
            subtotal += net_int

            tax_totals[tclass] = tax_totals.get(tclass, Decimal(0)) + Decimal(net_int)

        only_credit = all(line["quantity"] < 0 for line in inv["lines"])

        top_up = 0
        if not only_credit and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal

        if top_up > 0:
            tclass = minimum["tax_class"]
            tax_totals[tclass] = tax_totals.get(tclass, Decimal(0)) + Decimal(top_up)

        net_total = subtotal + top_up

        taxes = []
        for tclass in sorted(tax_totals.keys()):
            rate = tax_rates[tclass]
            taxable = tax_totals[tclass]
            raw = (taxable * Decimal(rate) / Decimal(10000))
            tax_int = round_tax(raw)
            taxes.append([tclass, tax_int])

        total = net_total + sum(t[1] for t in taxes)

        results.append({
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_customer": cust,
            "_issued": inv["issued"],
        })

    indexed = list(enumerate(results))
    # sort by issued descending with ties keeping original order:
    # first sort ascending by (issued, original_index), then reverse date order only
    indexed.sort(key=lambda item: (item[1]["_issued"], item[0]))
    # Now group consecutive same-date entries are in original order; reverse whole thing
    # to get descending dates, but that also reverses tie-order. Fix by negating index approach:
    indexed = sorted(
        enumerate(results),
        key=lambda item: item[0]
    )
    indexed.sort(key=lambda item: item[1]["_issued"], reverse=True)
    # The above reverse=True combined with stable sort on original enumerate order
    # preserves relative order for equal dates because Python's sort is stable
    # and we started from original order.

    # finally group by customer order, stable
    indexed.sort(key=lambda item: customer_order[item[1]["_customer"]])

    out = []
    for idx, r in indexed:
        out.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })
    return out

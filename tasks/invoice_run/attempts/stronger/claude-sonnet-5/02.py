import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def round_half_even_cent(x):
    # x is a Decimal
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))


def round_half_up_away(x):
    # round half away from zero
    if x >= 0:
        return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    else:
        return -int((-x).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    customer_discount = {c["id"]: c["discount"] for c in customers}
    customer_order = {c["id"]: i for i, c in enumerate(customers)}

    min_amount = minimum["amount"]
    min_tax_class = minimum["tax_class"]

    def get_tier_discount(volume):
        # volume: sum of quantities for a product (non-credit lines)
        # tiers in increasing order of up_to, last is None (no upper bound)
        prev_up_to = 0
        for tier in tiers:
            up_to = tier["up_to"]
            if up_to is None:
                return tier["discount"]
            if volume <= up_to:
                return tier["discount"]
            prev_up_to = up_to
        # shouldn't reach here
        return tiers[-1]["discount"]

    results = []

    for inv in invoices:
        cust_id = inv["customer"]
        cust_disc = customer_discount[cust_id]
        lines = inv["lines"]

        # compute volume per product (non-credit lines)
        volumes = {}
        for line in lines:
            if line["quantity"] > 0:
                p = line["product"]
                volumes[p] = volumes.get(p, 0) + line["quantity"]

        net_amounts_by_class = {}
        subtotal = 0

        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            product = line["product"]
            gross = Decimal(qty) * Decimal(unit_price)

            if qty < 0:
                # credit line - no volume discount
                vol_disc = Decimal(0)
            else:
                vol = volumes.get(product, 0)
                disc_bp = get_tier_discount(vol)
                vol_disc_raw = gross * Decimal(disc_bp) / Decimal(10000)
                vol_disc = Decimal(round_half_even_cent(vol_disc_raw))

            remaining = gross - vol_disc
            cust_disc_raw = remaining * Decimal(cust_disc) / Decimal(10000)
            cust_disc_rounded = Decimal(round_half_even_cent(cust_disc_raw))

            net = remaining - cust_disc_rounded
            net_int = int(net)

            subtotal += net_int
            net_amounts_by_class[tax_class] = net_amounts_by_class.get(tax_class, 0) + net_int

        # check if invoice has only credit lines
        has_non_credit = any(line["quantity"] > 0 for line in lines)

        top_up = 0
        if has_non_credit and subtotal < min_amount:
            top_up = min_amount - subtotal

        net_total = subtotal + top_up

        if top_up > 0:
            net_amounts_by_class[min_tax_class] = net_amounts_by_class.get(min_tax_class, 0) + top_up

        # compute taxes
        taxes = []
        for tax_class in sorted(net_amounts_by_class.keys()):
            taxable = net_amounts_by_class[tax_class]
            rate = tax_rates[tax_class]
            tax_raw = Decimal(taxable) * Decimal(rate) / Decimal(10000)
            tax_val = round_half_up_away(tax_raw)
            taxes.append([tax_class, tax_val])

        total = net_total + sum(t[1] for t in taxes)

        results.append({
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_customer": cust_id,
            "_issued": inv["issued"],
        })

    # sort by customer order, then by issued desc, preserving original order for ties
    for idx, r in enumerate(results):
        r["_idx"] = idx

    results.sort(key=lambda r: (customer_order[r["_customer"]], -_date_to_int(r["_issued"]), r["_idx"]))

    final = []
    for r in results:
        final.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })

    return final


def _date_to_int(date_str):
    y, m, d = date_str.split("-")
    return int(y) * 10000 + int(m) * 100 + int(d)

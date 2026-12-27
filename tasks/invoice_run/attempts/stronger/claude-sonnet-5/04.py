import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def round_half_even_cents(value):
    # value is a Decimal, round to whole number (cents already integer units, this rounds the discount)
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))


def round_half_up_away_from_zero(value):
    # round half away from zero
    if value >= 0:
        return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    else:
        return -int((-value).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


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
        # volume is total quantity (sum, could be negative but typically positive since credit lines excluded)
        # tiers in increasing up_to order, last has up_to None
        for tier in tiers:
            up_to = tier["up_to"]
            if up_to is None:
                return tier["discount"]
            if volume <= up_to:
                return tier["discount"]
        # shouldn't reach here
        return tiers[-1]["discount"]

    results = []

    for inv in invoices:
        cust_id = inv["customer"]
        cust_disc = customer_discount[cust_id]
        lines = inv["lines"]

        # compute volume per product (sum of quantity over non-credit lines)
        product_volume = {}
        for line in lines:
            if line["quantity"] > 0:
                p = line["product"]
                product_volume[p] = product_volume.get(p, 0) + line["quantity"]

        # process each line
        net_by_tax_class = {}
        subtotal = 0
        has_non_credit = False

        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            product = line["product"]

            gross = qty * unit_price

            if qty < 0:
                # credit line - no volume discount
                vol_discount = Decimal(0)
                remaining = Decimal(gross)
            else:
                has_non_credit = True
                volume = product_volume.get(product, 0)
                tier_disc_bps = get_tier_discount(volume)
                vol_discount_raw = Decimal(gross) * Decimal(tier_disc_bps) / Decimal(10000)
                vol_discount = Decimal(round_half_even_cents(vol_discount_raw))
                remaining = Decimal(gross) - vol_discount

            # customer discount on remaining
            cust_discount_raw = remaining * Decimal(cust_disc) / Decimal(10000)
            cust_discount = Decimal(round_half_even_cents(cust_discount_raw))

            net = remaining - cust_discount
            net_int = int(net)

            subtotal += net_int
            net_by_tax_class[tax_class] = net_by_tax_class.get(tax_class, 0) + net_int

        # minimum charge / top-up
        top_up = 0
        if has_non_credit:
            if subtotal < min_amount:
                top_up = min_amount - subtotal

        if top_up > 0:
            net_by_tax_class[min_tax_class] = net_by_tax_class.get(min_tax_class, 0) + top_up

        net_total = subtotal + top_up

        # compute taxes
        taxes = []
        for tax_class in sorted(net_by_tax_class.keys()):
            taxable = net_by_tax_class[tax_class]
            rate = tax_rates[tax_class]
            tax_raw = Decimal(taxable) * Decimal(rate) / Decimal(10000)
            tax_val = round_half_up_away_from_zero(tax_raw)
            taxes.append([tax_class, tax_val])

        total_tax = sum(t[1] for t in taxes)
        total = net_total + total_tax

        results.append({
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_customer": cust_id,
            "_issued": inv["issued"],
        })

    # sort by customer order, then by issued date descending, keeping original order for ties
    # use stable sort: first sort by original index (already in order), then by issued desc, then by customer order
    indexed_results = list(enumerate(results))

    def sort_key(item):
        idx, r = item
        cust_idx = customer_order[r["_customer"]]
        return (cust_idx,)

    # We need: group by customer in customer order; within group, sort by issued desc, ties keep input order
    # Stable sort approach: sort by issued descending (stable preserves input order for ties), then sort by customer index (stable)
    # First stable sort by issued descending
    step1 = sorted(indexed_results, key=lambda item: item[1]["_issued"], reverse=True)
    # Then stable sort by customer index
    step2 = sorted(step1, key=lambda item: customer_order[item[1]["_customer"]])

    final_results = []
    for idx, r in step2:
        final_results.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })

    return final_results

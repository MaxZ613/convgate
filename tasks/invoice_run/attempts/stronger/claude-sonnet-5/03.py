import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def round_half_even_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))


def round_half_away_from_zero(value: Decimal) -> int:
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
        # volume can be negative in theory? but credit lines excluded from volume sum
        # tiers cover ranges: (-inf? no, from 0 up), up_to defines upper bound of cumulative ranges
        prev_up_to = 0
        for tier in tiers:
            up_to = tier["up_to"]
            discount = tier["discount"]
            if up_to is None:
                return discount
            if volume <= up_to:
                return discount
            prev_up_to = up_to
        # shouldn't reach here since last tier has up_to None
        return tiers[-1]["discount"]

    results = []

    for invoice in invoices:
        inv_id = invoice["id"]
        cust_id = invoice["customer"]
        issued = invoice["issued"]
        lines = invoice["lines"]

        cust_disc = customer_discount[cust_id]

        # compute volume per product (excluding credit lines)
        product_volume = {}
        for line in lines:
            qty = line["quantity"]
            if qty > 0:
                product = line["product"]
                product_volume[product] = product_volume.get(product, 0) + qty

        # process each line
        net_by_class = {}
        subtotal = Decimal(0)

        has_non_credit = False

        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            product = line["product"]
            tax_class = line["tax_class"]

            gross = Decimal(qty) * Decimal(unit_price)

            if qty < 0:
                # credit line - no volume discount
                volume_discount = Decimal(0)
            else:
                has_non_credit = True
                volume = product_volume.get(product, 0)
                tier_discount_bp = get_tier_discount(volume)
                volume_discount_raw = gross * Decimal(tier_discount_bp) / Decimal(10000)
                volume_discount = Decimal(round_half_even_cents(volume_discount_raw))

            remaining = gross - volume_discount

            customer_discount_raw = remaining * Decimal(cust_disc) / Decimal(10000)
            customer_discount_amt = Decimal(round_half_even_cents(customer_discount_raw))

            net = remaining - customer_discount_amt

            subtotal += net

            net_by_class[tax_class] = net_by_class.get(tax_class, Decimal(0)) + net

        subtotal_int = int(subtotal)

        top_up = 0
        if has_non_credit:
            if subtotal_int < min_amount:
                top_up = min_amount - subtotal_int

        net_total = subtotal_int + top_up

        # add top_up to its tax class
        if top_up > 0:
            net_by_class[min_tax_class] = net_by_class.get(min_tax_class, Decimal(0)) + Decimal(top_up)

        # compute taxes
        taxes = []
        for tax_class in sorted(net_by_class.keys()):
            taxable = net_by_class[tax_class]
            rate = tax_rates[tax_class]
            tax_raw = taxable * Decimal(rate) / Decimal(10000)
            tax_amt = round_half_away_from_zero(tax_raw)
            taxes.append([tax_class, tax_amt])

        total = net_total + sum(t[1] for t in taxes)

        results.append({
            "id": inv_id,
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_customer": cust_id,
            "_issued": issued,
            "_orig_index": len(results)
        })

    # sort by customer order, then by issued date desc, then by original order
    def sort_key(item):
        cust_idx = customer_order[item["_customer"]]
        issued = item["_issued"]
        orig_idx = item["_orig_index"]
        return (cust_idx, issued, orig_idx)

    # We need issued descending within same customer, but orig_idx ascending for ties
    # So we sort with a key that handles this properly using negative trick won't work for strings
    # Instead do a stable sort: first sort by orig_idx (ascending), then by issued descending (stable), then by customer (stable)

    indexed_results = list(results)
    
    # Stable sort approach: sort by orig_idx first (ascending - this is default order)
    indexed_results.sort(key=lambda x: x["_orig_index"])
    # Then sort by issued date descending (stable sort preserves relative order for same date)
    indexed_results.sort(key=lambda x: x["_issued"], reverse=True)
    # Then sort by customer order (stable sort preserves relative order within same customer)
    indexed_results.sort(key=lambda x: customer_order[x["_customer"]])

    # clean up temp fields
    final_results = []
    for item in indexed_results:
        final_results.append({
            "id": item["id"],
            "top_up": item["top_up"],
            "net": item["net"],
            "taxes": item["taxes"],
            "total": item["total"]
        })

    return final_results

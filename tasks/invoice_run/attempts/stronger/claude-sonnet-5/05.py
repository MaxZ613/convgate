from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

def round_half_even_cent(x):
    # x is a Decimal or number, round to integer cents using banker's rounding
    d = Decimal(x)
    return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def round_half_away_from_zero(x):
    d = Decimal(x)
    if d >= 0:
        return int(d.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    else:
        return -int((-d).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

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
        # tiers are in increasing order of up_to, last has up_to None
        # volume falls in tier based on ranges
        for tier in tiers:
            up_to = tier["up_to"]
            if up_to is None:
                return tier["discount"]
            if volume <= up_to:
                return tier["discount"]
        # should not reach here
        return tiers[-1]["discount"]

    results = []

    for inv in invoices:
        inv_id = inv["id"]
        cust_id = inv["customer"]
        lines = inv["lines"]
        cust_disc = customer_discount[cust_id]

        # compute volume per product (excluding credit lines)
        volumes = {}
        for line in lines:
            if line["quantity"] > 0:
                prod = line["product"]
                volumes[prod] = volumes.get(prod, 0) + line["quantity"]

        # process each line
        net_by_class = {}
        subtotal = 0
        has_credit_only = True
        any_line = False

        for line in lines:
            any_line = True
            qty = line["quantity"]
            price = line["unit_price"]
            tax_class = line["tax_class"]
            product = line["product"]

            gross = qty * price

            if qty < 0:
                # credit line - no volume discount
                vol_discount = 0
            else:
                has_credit_only = False
                volume = volumes.get(product, 0)
                tier_disc_bp = get_tier_discount(volume)
                vol_discount = round_half_even_cent(Decimal(gross) * Decimal(tier_disc_bp) / Decimal(10000))

            remaining = gross - vol_discount
            cust_discount = round_half_even_cent(Decimal(remaining) * Decimal(cust_disc) / Decimal(10000))

            net = remaining - cust_discount

            subtotal += net

            net_by_class[tax_class] = net_by_class.get(tax_class, 0) + net

        # minimum charge / top-up
        top_up = 0
        if not has_credit_only:
            if subtotal < min_amount:
                top_up = min_amount - subtotal

        net_total = subtotal + top_up

        if top_up > 0:
            net_by_class[min_tax_class] = net_by_class.get(min_tax_class, 0) + top_up

        # compute taxes
        taxes = []
        for tax_class in sorted(net_by_class.keys()):
            taxable = net_by_class[tax_class]
            rate = tax_rates[tax_class]
            tax = round_half_away_from_zero(Decimal(taxable) * Decimal(rate) / Decimal(10000))
            taxes.append([tax_class, tax])

        total_tax = sum(t[1] for t in taxes)
        total = net_total + total_tax

        results.append({
            "id": inv_id,
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_customer": cust_id,
            "_issued": inv["issued"],
        })

    # sort: group by customer order, then by issued date descending, then by original input order
    # need to preserve original input order as tiebreaker
    indexed_results = list(enumerate(results))

    def sort_key(item):
        idx, r = item
        cust_idx = customer_order[r["_customer"]]
        issued = r["_issued"]
        return (cust_idx, issued)

    # First sort by original index to get stable order for same-day invoices (ascending),
    # but we want newest first within customer. So we sort by (-issued) effectively.
    # We'll do a custom sort: primary key customer_idx (asc), then issued (desc), then original index (asc)

    def full_sort_key(item):
        idx, r = item
        cust_idx = customer_order[r["_customer"]]
        issued = r["_issued"]
        return (cust_idx, issued)

    # Since we want issued descending but ties broken by original order ascending,
    # we can sort by (cust_idx, issued) with issued reversed via negation trick won't work on strings directly,
    # but we can sort stably: first sort by idx (already in order), then sort by issued descending (stable sort preserves original order for ties), then sort by cust_idx (stable).

    # Use Python's stable sort: sort multiple times from least significant to most significant key.
    # Step 1: sort by original index (already sorted)
    step1 = sorted(indexed_results, key=lambda item: item[0])
    # Step 2: sort by issued date descending (stable - ties keep previous order i.e. original index order)
    step2 = sorted(step1, key=lambda item: item[1]["_issued"], reverse=True)
    # Step 3: sort by customer index ascending (stable - ties keep step2 order)
    step3 = sorted(step2, key=lambda item: customer_order[item[1]["_customer"]])

    final_results = []
    for idx, r in step3:
        final_results.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })

    return final_results

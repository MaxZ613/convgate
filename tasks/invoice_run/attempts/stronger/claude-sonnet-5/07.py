from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def round_half_even_cents(value):
    # value is a Decimal representing cents (possibly fractional)
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))


def round_half_away_from_zero(value):
    # value is a Decimal; round half away from zero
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
        # volume is the sum of quantities (non-credit) for a product on an invoice
        # tiers in increasing order of up_to, last has up_to None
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
        inv_id = inv["id"]
        cust_id = inv["customer"]
        lines = inv["lines"]
        cust_disc = customer_discount[cust_id]

        # compute volume per product (non-credit lines only)
        volumes = {}
        for line in lines:
            if line["quantity"] > 0:
                product = line["product"]
                volumes[product] = volumes.get(product, 0) + line["quantity"]

        # process each line
        net_by_tax_class = {}
        total_net = 0
        has_non_credit = False

        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            product = line["product"]

            gross = qty * unit_price

            if qty < 0:
                # credit line - no volume discount
                volume_discount_amt = Decimal(0)
            else:
                has_non_credit = True
                volume = volumes.get(product, 0)
                tier_disc_bps = get_tier_discount(volume)
                # discount amount = gross * discount_bps / 10000
                raw_vd = Decimal(gross) * Decimal(tier_disc_bps) / Decimal(10000)
                vd_rounded = round_half_even_cents(raw_vd)
                volume_discount_amt = Decimal(vd_rounded)

            remaining = Decimal(gross) - volume_discount_amt

            raw_cd = remaining * Decimal(cust_disc) / Decimal(10000)
            cd_rounded = round_half_even_cents(raw_cd)
            customer_discount_amt = Decimal(cd_rounded)

            net_amount = int(remaining - customer_discount_amt)

            net_by_tax_class[tax_class] = net_by_tax_class.get(tax_class, 0) + net_amount
            total_net += net_amount

        # minimum charge / top-up
        top_up = 0
        if has_non_credit:
            if total_net < min_amount:
                top_up = min_amount - total_net

        net = total_net + top_up

        if top_up > 0:
            net_by_tax_class[min_tax_class] = net_by_tax_class.get(min_tax_class, 0) + top_up

        # compute taxes
        taxes = []
        for tax_class in sorted(net_by_tax_class.keys()):
            taxable = net_by_tax_class[tax_class]
            rate = tax_rates[tax_class]
            raw_tax = Decimal(taxable) * Decimal(rate) / Decimal(10000)
            tax_amt = round_half_away_from_zero(raw_tax)
            taxes.append([tax_class, tax_amt])

        total_tax = sum(t[1] for t in taxes)
        total = net + total_tax

        results.append({
            "id": inv_id,
            "top_up": top_up,
            "net": net,
            "taxes": taxes,
            "total": total,
            "_customer": cust_id,
            "_issued": inv["issued"],
        })

    # sort: group by customer order, then by issued date descending, 
    # keeping original input order for ties
    # first, attach original index for stable tie-breaking
    for idx, r in enumerate(results):
        r["_orig_idx"] = idx

    def sort_key(r):
        cust_idx = customer_order[r["_customer"]]
        # issued date descending -> use negative or reverse comparator
        # we'll sort by (cust_idx, -issued_as_sortable, orig_idx)
        issued = r["_issued"]
        return (cust_idx, issued, r["_orig_idx"])

    # We need issued descending within same customer, but orig_idx ascending for ties
    # Sort by cust_idx ascending, issued descending, orig_idx ascending
    results.sort(key=lambda r: (customer_order[r["_customer"]], r["_orig_idx"]))
    # stable sort by issued descending (keeps orig_idx order for same date)
    results.sort(key=lambda r: r["_issued"], reverse=True)
    # stable sort by customer order
    results.sort(key=lambda r: customer_order[r["_customer"]])

    # clean up temp fields
    output = []
    for r in results:
        output.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })

    return output

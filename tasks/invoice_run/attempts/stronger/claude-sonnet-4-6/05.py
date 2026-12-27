def solve(data):
    import decimal

    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    customer_map = {c["id"]: c["discount"] for c in customers}
    customer_order = {c["id"]: i for i, c in enumerate(customers)}

    D = decimal.Decimal
    ONE = D('1')
    HALF_EVEN = decimal.ROUND_HALF_EVEN
    HALF_UP = decimal.ROUND_HALF_UP  # rounds half away from zero

    def round_he(numerator, denominator=10000):
        return int((D(numerator) / D(denominator)).quantize(ONE, rounding=HALF_EVEN))

    def round_hu(numerator, denominator=10000):
        return int((D(numerator) / D(denominator)).quantize(ONE, rounding=HALF_UP))

    def find_tier_discount(volume):
        for tier in tiers:
            if tier["up_to"] is None or volume <= tier["up_to"]:
                return tier["discount"]
        return tiers[-1]["discount"]

    results = []

    for inv_idx, inv in enumerate(invoices):
        customer_id = inv["customer"]
        customer_discount = customer_map[customer_id]
        lines = inv["lines"]

        # Compute product volumes (sum of positive quantities only)
        product_volume = {}
        for line in lines:
            if line["quantity"] > 0:
                p = line["product"]
                product_volume[p] = product_volume.get(p, 0) + line["quantity"]

        line_nets = []
        for line in lines:
            qty = line["quantity"]
            unit_price = line["unit_price"]
            tax_class = line["tax_class"]
            product = line["product"]

            gross = qty * unit_price

            if qty > 0:  # non-credit line
                volume = product_volume.get(product, 0)
                vol_rate = find_tier_discount(volume)
                vol_discount = round_he(gross * vol_rate)
                after_vol = gross - vol_discount
            else:  # credit line: no volume discount
                vol_discount = 0
                after_vol = gross

            cust_discount = round_he(after_vol * customer_discount)
            net = gross - vol_discount - cust_discount
            line_nets.append((net, tax_class))

        subtotal = sum(n for n, _ in line_nets)
        all_credit = all(line["quantity"] < 0 for line in lines)

        if not all_credit and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal
        else:
            top_up = 0

        net_total = subtotal + top_up

        # Build tax class net amounts
        tax_class_net = {}
        for net_amt, tc in line_nets:
            tax_class_net[tc] = tax_class_net.get(tc, 0) + net_amt

        if top_up > 0:
            min_tc = minimum["tax_class"]
            tax_class_net[min_tc] = tax_class_net.get(min_tc, 0) + top_up

        # Determine output tax classes
        output_classes = set(tc for _, tc in line_nets)
        if top_up > 0:
            output_classes.add(minimum["tax_class"])

        taxes = []
        for tc in sorted(output_classes):
            taxable = tax_class_net.get(tc, 0)
            rate = tax_rates[tc]
            taxes.append([tc, round_hu(taxable * rate)])

        total = net_total + sum(t for _, t in taxes)

        results.append({
            "_cust_order": customer_order[customer_id],
            "_issued": inv["issued"],
            "_idx": inv_idx,
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
        })

    def sort_key(r):
        issued_int = int(r["_issued"].replace("-", ""))
        return (r["_cust_order"], -issued_int, r["_idx"])

    results.sort(key=sort_key)

    return [
        {"id": r["id"], "top_up": r["top_up"], "net": r["net"],
         "taxes": r["taxes"], "total": r["total"]}
        for r in results
    ]

def solve(data):
    def round_half_even(num, den):
        # den > 0; num may be negative
        q, r = divmod(num, den)
        twice = 2 * r
        if twice > den or (twice == den and q % 2 == 1):
            q += 1
        return q

    def round_half_away(num, den):
        # den > 0; exact half goes away from zero
        if num < 0:
            return -((2 * (-num) + den) // (2 * den))
        return (2 * num + den) // (2 * den)

    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    min_amt = minimum["amount"]
    min_cls = minimum["tax_class"]
    invoices = data["invoices"]

    cust_disc = {c["id"]: c["discount"] for c in customers}

    def tier_discount(volume):
        for t in tiers:
            if t["up_to"] is None or volume <= t["up_to"]:
                return t["discount"]
        return 0

    by_customer = {}
    for inv in invoices:
        by_customer.setdefault(inv["customer"], []).append(inv)

    result = []
    for cust in customers:
        cid = cust["id"]
        invs = by_customer.get(cid, [])
        # stable sort, newest first; equal dates keep input order
        invs = sorted(invs, key=lambda x: x["issued"], reverse=True)
        cd = cust_disc[cid]
        for inv in invs:
            lines = inv["lines"]
            # volume per product, credit lines excluded
            volume = {}
            for ln in lines:
                if ln["quantity"] > 0:
                    volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

            subtotal = 0
            class_net = {}
            has_positive = False
            for ln in lines:
                q = ln["quantity"]
                p = ln["unit_price"]
                gross = q * p
                if q > 0:
                    has_positive = True
                    vd = round_half_even(gross * tier_discount(volume[ln["product"]]), 10000)
                else:
                    vd = 0
                rest = gross - vd
                cdisc = round_half_even(rest * cd, 10000)
                net = gross - vd - cdisc
                subtotal += net
                cls = ln["tax_class"]
                class_net[cls] = class_net.get(cls, 0) + net
                class_net.setdefault(cls, 0)

            top_up = 0
            if has_positive and subtotal < min_amt:
                top_up = min_amt - subtotal

            net_total = subtotal + top_up

            classes = set(class_net.keys())
            if top_up > 0:
                classes.add(min_cls)
                class_net[min_cls] = class_net.get(min_cls, 0) + top_up

            taxes = []
            tax_sum = 0
            for cls in sorted(classes):
                taxable = class_net.get(cls, 0)
                tax = round_half_away(taxable * tax_rates[cls], 10000)
                taxes.append([cls, tax])
                tax_sum += tax

            result.append({
                "id": inv["id"],
                "top_up": int(top_up),
                "net": int(net_total),
                "taxes": taxes,
                "total": int(net_total + tax_sum),
            })
    return result

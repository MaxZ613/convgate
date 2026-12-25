def solve(data):
    def div_half_even(n, d):
        # d > 0
        q, r = divmod(n, d)
        if 2 * r > d or (2 * r == d and q % 2 == 1):
            q += 1
        return q

    def div_half_away(n, d):
        s = -1 if n < 0 else 1
        a = abs(n)
        return s * ((2 * a + d) // (2 * d))

    customers = data["customers"]
    tiers = data["tiers"]
    rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    def tier_discount(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    def process(inv, cdisc):
        lines = inv["lines"]
        vol = {}
        for ln in lines:
            if ln["quantity"] > 0:
                vol[ln["product"]] = vol.get(ln["product"], 0) + ln["quantity"]
        class_sum = {}
        subtotal = 0
        has_positive = False
        for ln in lines:
            gross = ln["quantity"] * ln["unit_price"]
            if ln["quantity"] > 0:
                has_positive = True
                td = tier_discount(vol[ln["product"]])
                vd = div_half_even(gross * td, 10000)
            else:
                vd = 0
            cd = div_half_even((gross - vd) * cdisc, 10000)
            net = gross - vd - cd
            subtotal += net
            c = ln["tax_class"]
            class_sum[c] = class_sum.get(c, 0) + net
        top_up = 0
        if has_positive and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal
        if top_up > 0:
            mc = minimum["tax_class"]
            class_sum[mc] = class_sum.get(mc, 0) + top_up
        net_total = subtotal + top_up
        taxes = []
        tax_total = 0
        for c in sorted(class_sum):
            t = div_half_away(class_sum[c] * rates[c], 10000)
            taxes.append([c, t])
            tax_total += t
        return {"id": inv["id"], "top_up": top_up, "net": net_total,
                "taxes": taxes, "total": net_total + tax_total}

    result = []
    for cust in customers:
        invs = [i for i in invoices if i["customer"] == cust["id"]]
        invs.sort(key=lambda i: i["issued"], reverse=True)
        for inv in invs:
            result.append(process(inv, cust["discount"]))
    return result

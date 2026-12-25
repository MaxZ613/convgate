def solve(data):
    def rdiv_even(n, d):
        q, r = divmod(n, d)
        if 2 * r > d:
            return q + 1
        if 2 * r == d:
            return q if q % 2 == 0 else q + 1
        return q

    def rdiv_away(n, d):
        s = -1 if n < 0 else 1
        return s * ((abs(n) * 2 + d) // (2 * d))

    tiers = data["tiers"]
    rates = data["tax_rates"]
    min_amt = data["minimum"]["amount"]
    min_cls = data["minimum"]["tax_class"]

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    by_customer = {}
    for inv in data["invoices"]:
        by_customer.setdefault(inv["customer"], []).append(inv)

    cust_disc = {c["id"]: c["discount"] for c in data["customers"]}

    def process(inv):
        cd = cust_disc[inv["customer"]]
        vols = {}
        for ln in inv["lines"]:
            if ln["quantity"] > 0:
                vols[ln["product"]] = vols.get(ln["product"], 0) + ln["quantity"]
        class_net = {}
        subtotal = 0
        all_credit = True
        for ln in inv["lines"]:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            if q > 0:
                all_credit = False
                vd = rdiv_even(gross * tier_disc(vols[ln["product"]]), 10000)
            else:
                vd = 0
            cdisc = rdiv_even((gross - vd) * cd, 10000)
            net = gross - vd - cdisc
            subtotal += net
            class_net[ln["tax_class"]] = class_net.get(ln["tax_class"], 0) + net
        top_up = 0
        if not all_credit and subtotal < min_amt:
            top_up = min_amt - subtotal
        classes = dict(class_net)
        if top_up > 0:
            classes[min_cls] = classes.get(min_cls, 0) + top_up
        net_total = subtotal + top_up
        taxes = []
        tsum = 0
        for cls in sorted(classes):
            t = rdiv_away(classes[cls] * rates[cls], 10000)
            taxes.append([cls, t])
            tsum += t
        return {"id": inv["id"], "top_up": top_up, "net": net_total,
                "taxes": taxes, "total": net_total + tsum}

    out = []
    for c in data["customers"]:
        invs = by_customer.get(c["id"], [])
        invs = sorted(invs, key=lambda i: i["issued"], reverse=True)
        for inv in invs:
            out.append(process(inv))
    return out

def solve(data):
    def rhe(n, d):
        # round n/d to nearest integer, ties to even (d > 0)
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d and q % 2 == 1:
            q += 1
        return q

    def raz(n, d):
        # round n/d to nearest integer, ties away from zero (d > 0)
        s = -1 if n < 0 else 1
        a = abs(n)
        return s * ((2 * a + d) // (2 * d))

    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]
    cust_disc = {c["id"]: c["discount"] for c in data["customers"]}

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    def process(inv):
        cd = cust_disc[inv["customer"]]
        lines = inv["lines"]
        vols = {}
        for l in lines:
            if l["quantity"] > 0:
                vols[l["product"]] = vols.get(l["product"], 0) + l["quantity"]
        class_sum = {}
        subtotal = 0
        all_credit = True
        for l in lines:
            gross = l["quantity"] * l["unit_price"]
            if l["quantity"] > 0:
                all_credit = False
                td = tier_disc(vols[l["product"]])
                vd = rhe(gross * td, 10000)
            else:
                vd = 0
            cdisc = rhe((gross - vd) * cd, 10000)
            net = gross - vd - cdisc
            subtotal += net
            class_sum[l["tax_class"]] = class_sum.get(l["tax_class"], 0) + net
        top_up = 0
        if not all_credit and subtotal < mn["amount"]:
            top_up = mn["amount"] - subtotal
        if top_up > 0:
            tc = mn["tax_class"]
            class_sum[tc] = class_sum.get(tc, 0) + top_up
        net_total = subtotal + top_up
        taxes = []
        tsum = 0
        for tc in sorted(class_sum):
            t = raz(class_sum[tc] * rates[tc], 10000)
            taxes.append([tc, t])
            tsum += t
        return {"id": inv["id"], "top_up": top_up, "net": net_total,
                "taxes": taxes, "total": net_total + tsum}

    out = []
    for c in data["customers"]:
        invs = [i for i in data["invoices"] if i["customer"] == c["id"]]
        invs.sort(key=lambda i: i["issued"], reverse=True)
        for i in invs:
            out.append(process(i))
    return out

def solve(data):
    def rhe(n, d):
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d:
            if q % 2:
                q += 1
        return q

    def raz(n, d):
        a = abs(n)
        q = (2 * a + d) // (2 * d)
        return q if n >= 0 else -q

    cust = {c["id"]: c["discount"] for c in data["customers"]}
    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    def process(inv):
        cd = cust[inv["customer"]]
        vols = {}
        for l in inv["lines"]:
            if l["quantity"] > 0:
                vols[l["product"]] = vols.get(l["product"], 0) + l["quantity"]
        classes = {}
        subtotal = 0
        for l in inv["lines"]:
            gross = l["quantity"] * l["unit_price"]
            if l["quantity"] > 0:
                vd = rhe(gross * tier_disc(vols[l["product"]]), 10000)
            else:
                vd = 0
            c = rhe((gross - vd) * cd, 10000)
            net = gross - vd - c
            subtotal += net
            classes[l["tax_class"]] = classes.get(l["tax_class"], 0) + net
        top = 0
        all_credit = all(l["quantity"] < 0 for l in inv["lines"])
        if not all_credit and subtotal < mn["amount"]:
            top = mn["amount"] - subtotal
        if top > 0:
            tc = mn["tax_class"]
            classes[tc] = classes.get(tc, 0) + top
        net_total = subtotal + top
        taxes = []
        tsum = 0
        for k in sorted(classes):
            t = raz(classes[k] * rates[k], 10000)
            taxes.append([k, t])
            tsum += t
        return {"id": inv["id"], "top_up": top, "net": net_total,
                "taxes": taxes, "total": net_total + tsum}

    out = []
    for c in data["customers"]:
        invs = [i for i in data["invoices"] if i["customer"] == c["id"]]
        invs.sort(key=lambda i: i["issued"], reverse=True)
        for i in invs:
            out.append(process(i))
    return out

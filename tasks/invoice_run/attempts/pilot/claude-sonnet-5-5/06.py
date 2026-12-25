def solve(data):
    def div_he(n, d):
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d:
            if q % 2 == 1:
                q += 1
        return q

    def tax_round(n, rate):
        a = abs(n) * rate
        v = (a + 5000) // 10000
        return -v if n < 0 else v

    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]
    cust = {c["id"]: c["discount"] for c in data["customers"]}

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    def process(inv):
        cd = cust[inv["customer"]]
        lines = inv["lines"]
        vols = {}
        for l in lines:
            if l["quantity"] > 0:
                vols[l["product"]] = vols.get(l["product"], 0) + l["quantity"]
        subtotal = 0
        classes = {}
        all_credit = True
        for l in lines:
            gross = l["quantity"] * l["unit_price"]
            if l["quantity"] > 0:
                all_credit = False
                td = tier_disc(vols[l["product"]])
                vd = div_he(gross * td, 10000)
            else:
                vd = 0
            cdisc = div_he((gross - vd) * cd, 10000)
            net = gross - vd - cdisc
            subtotal += net
            classes[l["tax_class"]] = classes.get(l["tax_class"], 0) + net
        top = 0
        if not all_credit and subtotal < mn["amount"]:
            top = mn["amount"] - subtotal
        if top > 0:
            mc = mn["tax_class"]
            classes[mc] = classes.get(mc, 0) + top
        taxes = []
        for k in sorted(classes):
            taxes.append([k, tax_round(classes[k], rates[k])])
        net_total = subtotal + top
        total = net_total + sum(t[1] for t in taxes)
        return {"id": inv["id"], "top_up": top, "net": net_total,
                "taxes": taxes, "total": total}

    result = []
    for c in data["customers"]:
        invs = [i for i in data["invoices"] if i["customer"] == c["id"]]
        invs.sort(key=lambda i: i["issued"], reverse=True)
        for i in invs:
            result.append(process(i))
    return result

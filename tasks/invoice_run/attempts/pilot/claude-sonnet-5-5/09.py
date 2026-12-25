def solve(data):
    def rhe(n, d):
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d and q % 2 == 1:
            q += 1
        return q

    def raz(n, d):
        a = abs(n)
        q, r = divmod(a, d)
        if 2 * r >= d:
            q += 1
        return -q if n < 0 else q

    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    by_cust = {}
    for inv in data["invoices"]:
        by_cust.setdefault(inv["customer"], []).append(inv)

    out = []
    for c in data["customers"]:
        invs = sorted(by_cust.get(c["id"], []), key=lambda i: i["issued"], reverse=True)
        cd = c["discount"]
        for inv in invs:
            vols = {}
            for l in inv["lines"]:
                if l["quantity"] > 0:
                    vols[l["product"]] = vols.get(l["product"], 0) + l["quantity"]
            subtotal = 0
            classes = {}
            has_pos = False
            for l in inv["lines"]:
                gross = l["quantity"] * l["unit_price"]
                if l["quantity"] > 0:
                    has_pos = True
                    td = tier_disc(vols[l["product"]])
                    vd = rhe(gross * td, 10000)
                else:
                    vd = 0
                cdv = rhe((gross - vd) * cd, 10000)
                net = gross - vd - cdv
                subtotal += net
                classes[l["tax_class"]] = classes.get(l["tax_class"], 0) + net
            top_up = 0
            if has_pos and subtotal < mn["amount"]:
                top_up = mn["amount"] - subtotal
            if top_up > 0:
                k = mn["tax_class"]
                classes[k] = classes.get(k, 0) + top_up
            net_total = subtotal + top_up
            taxes = []
            tsum = 0
            for k in sorted(classes):
                t = raz(classes[k] * rates[k], 10000)
                taxes.append([k, t])
                tsum += t
            out.append({"id": inv["id"], "top_up": top_up, "net": net_total,
                        "taxes": taxes, "total": net_total + tsum})
    return out

def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]
    invoices = data["invoices"]

    def rhe(n, d=10000):
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d:
            q += q & 1
        return q

    def rha(n, rate):
        s = -1 if n < 0 else 1
        return s * ((abs(n) * rate + 5000) // 10000)

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    cust_disc = {c["id"]: c["discount"] for c in customers}

    def process(inv):
        cd = cust_disc[inv["customer"]]
        lines = inv["lines"]
        vols = {}
        for l in lines:
            if l["quantity"] > 0:
                vols[l["product"]] = vols.get(l["product"], 0) + l["quantity"]
        taxable = {}
        subtotal = 0
        for l in lines:
            gross = l["quantity"] * l["unit_price"]
            if l["quantity"] > 0:
                vd = rhe(gross * tier_disc(vols[l["product"]]))
            else:
                vd = 0
            cdisc = rhe((gross - vd) * cd)
            net = gross - vd - cdisc
            subtotal += net
            taxable[l["tax_class"]] = taxable.get(l["tax_class"], 0) + net
        top_up = 0
        all_credit = all(l["quantity"] < 0 for l in lines)
        if not all_credit and subtotal < mn["amount"]:
            top_up = mn["amount"] - subtotal
        if top_up > 0:
            taxable[mn["tax_class"]] = taxable.get(mn["tax_class"], 0) + top_up
        net_total = subtotal + top_up
        taxes = []
        tsum = 0
        for cls in sorted(taxable):
            t = rha(taxable[cls], rates[cls])
            taxes.append([cls, t])
            tsum += t
        return {"id": inv["id"], "top_up": top_up, "net": net_total,
                "taxes": taxes, "total": net_total + tsum}

    out = []
    for c in customers:
        mine = [i for i in invoices if i["customer"] == c["id"]]
        mine.sort(key=lambda i: i["issued"], reverse=True)
        for inv in mine:
            out.append(process(inv))
    return out

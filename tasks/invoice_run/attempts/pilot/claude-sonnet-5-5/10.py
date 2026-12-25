def solve(data):
    def rdiv_even(n, d):
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d:
            if q % 2 == 1:
                q += 1
        return q

    def rdiv_away(n, d):
        s = -1 if n < 0 else 1
        n = abs(n)
        return s * ((2 * n + d) // (2 * d))

    tiers = data["tiers"]
    rates = data["tax_rates"]
    min_amt = data["minimum"]["amount"]
    min_cls = data["minimum"]["tax_class"]

    def tier_disc(vol):
        for t in tiers:
            if t["up_to"] is None or vol <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    by_cust = {}
    for inv in data["invoices"]:
        by_cust.setdefault(inv["customer"], []).append(inv)

    def process(inv, cdisc):
        lines = inv["lines"]
        vol = {}
        for l in lines:
            if l["quantity"] > 0:
                vol[l["product"]] = vol.get(l["product"], 0) + l["quantity"]
        nets = {}
        subtotal = 0
        for l in lines:
            gross = l["quantity"] * l["unit_price"]
            if l["quantity"] > 0:
                td = tier_disc(vol[l["product"]])
                vd = rdiv_even(gross * td, 10000)
            else:
                vd = 0
            cd = rdiv_even((gross - vd) * cdisc, 10000)
            net = gross - vd - cd
            subtotal += net
            nets[l["tax_class"]] = nets.get(l["tax_class"], 0) + net
        all_credit = all(l["quantity"] < 0 for l in lines)
        top_up = 0
        if not all_credit and subtotal < min_amt:
            top_up = min_amt - subtotal
        if top_up > 0:
            nets[min_cls] = nets.get(min_cls, 0) + top_up
        taxes = []
        tot_tax = 0
        for cls in sorted(nets):
            t = rdiv_away(nets[cls] * rates[cls], 10000)
            taxes.append([cls, t])
            tot_tax += t
        net = subtotal + top_up
        return {"id": inv["id"], "top_up": top_up, "net": net,
                "taxes": taxes, "total": net + tot_tax}

    out = []
    for c in data["customers"]:
        invs = by_cust.get(c["id"], [])
        invs = sorted(invs, key=lambda i: i["issued"], reverse=True)
        for inv in invs:
            out.append(process(inv, c["discount"]))
    return out

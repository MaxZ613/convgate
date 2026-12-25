def solve(data):
    def rdiv_even(n, d):
        q, r = divmod(n, d)
        if 2 * r > d:
            q += 1
        elif 2 * r == d:
            q += q % 2
        return q

    def tax_round(n, rate):
        a = abs(n) * rate
        v = (a + 5000) // 10000
        return v if n >= 0 else -v

    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]["amount"]
    mcls = data["minimum"]["tax_class"]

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
            for ln in inv["lines"]:
                if ln["quantity"] > 0:
                    vols[ln["product"]] = vols.get(ln["product"], 0) + ln["quantity"]
            subtotal = 0
            class_amt = {}
            all_credit = True
            for ln in inv["lines"]:
                q = ln["quantity"]
                gross = q * ln["unit_price"]
                if q > 0:
                    all_credit = False
                    td = tier_disc(vols[ln["product"]])
                    vd = rdiv_even(gross * td, 10000)
                else:
                    vd = 0
                cdisc = rdiv_even((gross - vd) * cd, 10000)
                net = gross - vd - cdisc
                subtotal += net
                class_amt[ln["tax_class"]] = class_amt.get(ln["tax_class"], 0) + net
            top_up = 0
            if not all_credit and subtotal < mn:
                top_up = mn - subtotal
            if top_up > 0:
                class_amt[mcls] = class_amt.get(mcls, 0) + top_up
            net_total = subtotal + top_up
            taxes = []
            tsum = 0
            for cls in sorted(class_amt):
                t = tax_round(class_amt[cls], rates[cls])
                taxes.append([cls, t])
                tsum += t
            out.append({"id": inv["id"], "top_up": top_up, "net": net_total,
                        "taxes": taxes, "total": net_total + tsum})
    return out

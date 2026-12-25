def solve(data):
    def rhe(num, den):
        q, r = divmod(num, den)
        r2 = 2 * r
        if r2 > den or (r2 == den and q % 2 == 1):
            q += 1
        return q

    def raz(num, den):
        s = -1 if num < 0 else 1
        q, r = divmod(abs(num), den)
        if 2 * r >= den:
            q += 1
        return s * q

    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]["amount"]
    mncls = data["minimum"]["tax_class"]

    def tier_disc(v):
        for t in tiers:
            if t["up_to"] is None or v <= t["up_to"]:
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
            vol = {}
            for l in inv["lines"]:
                if l["quantity"] > 0:
                    vol[l["product"]] = vol.get(l["product"], 0) + l["quantity"]
            sub = 0
            cls = {}
            has_pos = False
            for l in inv["lines"]:
                gross = l["quantity"] * l["unit_price"]
                if l["quantity"] > 0:
                    has_pos = True
                    td = tier_disc(vol[l["product"]])
                    vd = rhe(gross * td, 10000)
                else:
                    vd = 0
                cdisc = rhe((gross - vd) * cd, 10000)
                net = gross - vd - cdisc
                sub += net
                cls[l["tax_class"]] = cls.get(l["tax_class"], 0) + net
            top = 0
            if has_pos and sub < mn:
                top = mn - sub
            if top > 0:
                cls[mncls] = cls.get(mncls, 0) + top
                # ensure class appears
            net_total = sub + top
            taxes = []
            tsum = 0
            for k in sorted(cls):
                t = raz(cls[k] * rates[k], 10000)
                taxes.append([k, t])
                tsum += t
            out.append({"id": inv["id"], "top_up": top, "net": net_total,
                        "taxes": taxes, "total": net_total + tsum})
    return out

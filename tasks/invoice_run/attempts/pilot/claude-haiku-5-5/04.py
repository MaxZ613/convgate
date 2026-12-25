from fractions import Fraction


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]
    invoices = data["invoices"]

    cust_disc = {c["id"]: int(c["discount"]) for c in customers}

    def tier_rate(v):
        for t in tiers:
            if t["up_to"] is None or v <= t["up_to"]:
                return int(t["discount"])
        return 0

    def rnd_even(num, den=10000):
        # nearest cent, exact half goes to even
        return int(round(Fraction(num, den)))

    def rnd_away(num, den=10000):
        # nearest cent, exact half goes away from zero
        sign = -1 if num < 0 else 1
        a = abs(num)
        r = (2 * a + den) // (2 * den)
        return sign * r

    def process(inv):
        lines = inv["lines"]
        vol = {}
        for l in lines:
            if l["quantity"] > 0:
                vol[l["product"]] = vol.get(l["product"], 0) + l["quantity"]

        cust_rate = cust_disc[inv["customer"]]
        cls_net = {}
        subtotal = 0
        has_nc = False
        classes = set()
        for l in lines:
            q = l["quantity"]
            p = l["unit_price"]
            tc = l["tax_class"]
            classes.add(tc)
            gross = q * p
            if q > 0:
                has_nc = True
                vd = rnd_even(gross * tier_rate(vol[l["product"]]))
            else:
                vd = 0
            cd = rnd_even((gross - vd) * cust_rate)
            net = gross - vd - cd
            cls_net[tc] = cls_net.get(tc, 0) + net
            subtotal += net

        top = 0
        if has_nc and subtotal < mn["amount"]:
            top = mn["amount"] - subtotal

        mclass = mn["tax_class"]
        if top > 0:
            classes.add(mclass)

        taxes = []
        tax_sum = 0
        for c in sorted(classes):
            taxable = cls_net.get(c, 0)
            if c == mclass:
                taxable += top
            tax = rnd_away(taxable * int(rates[c]))
            taxes.append([c, tax])
            tax_sum += tax

        net_total = subtotal + top
        return {
            "id": inv["id"],
            "top_up": top,
            "net": net_total,
            "taxes": taxes,
            "total": net_total + tax_sum,
        }

    out = []
    for cust in customers:
        cid = cust["id"]
        mine = [inv for inv in invoices if inv["customer"] == cid]
        mine.sort(key=lambda inv: inv["issued"], reverse=True)
        for inv in mine:
            out.append(process(inv))
    return out

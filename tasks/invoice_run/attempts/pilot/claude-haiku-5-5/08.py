from fractions import Fraction


def _round_half_even(num, den):
    # Nearest integer to num/den, exact half goes to even.
    return round(Fraction(num, den))


def _round_half_away(num, den):
    # Nearest integer to num/den, exact half goes away from zero.
    sign = -1 if num < 0 else 1
    a = abs(num)
    q, r = divmod(a, den)
    if 2 * r >= den:
        q += 1
    return sign * q


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_disc = {c["id"]: c["discount"] for c in customers}

    def tier_discount(volume):
        for t in tiers:
            if t["up_to"] is None or volume <= t["up_to"]:
                return t["discount"]
        return 0

    results_by_customer = {}
    for inv in invoices:
        lines = inv["lines"]
        # Volume per product, credit lines excluded.
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cdisc = cust_disc[inv["customer"]]
        has_positive = any(ln["quantity"] > 0 for ln in lines)

        subtotal = 0
        nets = []  # (tax_class, net)
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vd = _round_half_even(gross * tier_discount(volume[ln["product"]]), 10000)
            else:
                vd = 0
            base = gross - vd
            cd = _round_half_even(base * cdisc, 10000)
            net = gross - vd - cd
            subtotal += net
            nets.append((ln["tax_class"], net))

        top_up = 0
        if has_positive and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal

        net_total = subtotal + top_up

        taxable = {}
        for cls, net in nets:
            taxable[cls] = taxable.get(cls, 0) + net
        if top_up > 0:
            mc = minimum["tax_class"]
            taxable[mc] = taxable.get(mc, 0) + top_up

        taxes = []
        tax_sum = 0
        for cls in sorted(taxable.keys()):
            tax = _round_half_away(taxable[cls] * tax_rates[cls], 10000)
            taxes.append([cls, tax])
            tax_sum += tax

        out = {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": net_total + tax_sum,
        }
        results_by_customer.setdefault(inv["customer"], []).append((inv["issued"], out))

    result = []
    for c in customers:
        cid = c["id"]
        items = results_by_customer.get(cid, [])
        # Newest first; stable sort keeps input order for same-day invoices.
        items.sort(key=lambda x: x[0], reverse=True)
        for _, out in items:
            result.append(out)
    return result

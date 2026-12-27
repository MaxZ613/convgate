from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def _round_half_even_bp(numer, denom=10000):
    # numer/denom rounded to nearest integer, exact half to even
    q = Decimal(numer) / Decimal(denom)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def _round_half_away_bp(numer, denom=10000):
    # numer/denom rounded to nearest integer, exact half away from zero
    q = Decimal(numer) / Decimal(denom)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_UP)) if q >= 0 else -int(
        (-q).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    )


def _tier_discount(tiers, volume):
    # tiers in increasing order of up_to; last has up_to None
    lower = 0
    for t in tiers:
        up = t["up_to"]
        if up is None or volume <= up:
            return t["discount"]
        lower = up
    return tiers[-1]["discount"]


def _sort_key_tax_class(s):
    # digits before letters, alphabetical otherwise
    return s


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}

    results_by_id = {}
    for inv in invoices:
        lines = inv["lines"]

        # volume per product (non-credit semantics: sum of quantities of all lines naming product,
        # but credit lines are left out of the sum)
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cdisc = cust_discount[inv["customer"]]
        net_by_class = {}
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            if q > 0:
                vd_rate = _tier_discount(tiers, volume[ln["product"]])
                vol_disc = _round_half_even_bp(gross * vd_rate)
            else:
                vol_disc = 0
            after_vol = gross - vol_disc
            cust_disc = _round_half_even_bp(after_vol * cdisc)
            net = gross - vol_disc - cust_disc
            subtotal += net
            tc = ln["tax_class"]
            net_by_class[tc] = net_by_class.get(tc, 0) + net

        top_up = 0
        has_positive = any(ln["quantity"] > 0 for ln in lines)
        if has_positive and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal
        if top_up > 0:
            mc = minimum["tax_class"]
            net_by_class[mc] = net_by_class.get(mc, 0) + top_up
        elif top_up == 0 and False:
            pass

        net_total = subtotal + top_up

        taxes = []
        tax_sum = 0
        for tc in sorted(net_by_class.keys(), key=_sort_key_tax_class):
            # class appears if it has at least one line, or it is the top-up class with top_up > 0
            present = any(ln["tax_class"] == tc for ln in lines) or (
                top_up > 0 and tc == minimum["tax_class"]
            )
            if not present:
                continue
            taxable = net_by_class[tc]
            tax = _round_half_away_bp(taxable * tax_rates[tc])
            taxes.append([tc, tax])
            tax_sum += tax

        total = net_total + tax_sum
        results_by_id[inv["id"]] = {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
        }

    out = []
    for c in customers:
        mine = [inv for inv in invoices if inv["customer"] == c["id"]]
        mine.sort(key=lambda inv: inv["issued"], reverse=True)
        # stable sort keeps input order for same-day invoices
        for inv in mine:
            out.append(results_by_id[inv["id"]])
    return out

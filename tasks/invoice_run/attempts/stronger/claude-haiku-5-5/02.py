from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict


def _round_half_even(numerator, denominator):
    # Integer rational rounding, half to even. denominator > 0.
    q, r = divmod(numerator, denominator)
    twice = 2 * r
    if twice > denominator:
        q += 1
    elif twice == denominator:
        if q % 2 != 0:
            q += 1
    return q


def _round_half_away(numerator, denominator):
    # Integer rational rounding, half away from zero. denominator > 0.
    sign = -1 if numerator < 0 else 1
    n = abs(numerator)
    q, r = divmod(n, denominator)
    if 2 * r >= denominator:
        q += 1
    return sign * q


def _tier_discount(volume, tiers):
    # volume is positive here; tiers sorted increasing, last up_to is None.
    lower = 0
    for tier in tiers:
        up = tier["up_to"]
        if up is None or volume <= up:
            return tier["discount"]
        lower = up
    return tiers[-1]["discount"]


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

        # Volume per product, credit lines excluded.
        volume = defaultdict(int)
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] += ln["quantity"]

        cdisc = cust_discount[inv["customer"]]

        net_by_class = defaultdict(int)
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p

            if q > 0:
                vd_rate = _tier_discount(volume[ln["product"]], tiers)
            else:
                vd_rate = 0
            # Volume discount: gross * rate / 10000, rounded half-even.
            vol_disc = _round_half_even(gross * vd_rate, 10000)

            after_vol = gross - vol_disc
            cust_disc = _round_half_even(after_vol * cdisc, 10000)

            net = gross - vol_disc - cust_disc
            net_by_class[ln["tax_class"]] += net
            subtotal += net

        top_up = 0
        if subtotal < minimum["amount"] and any(ln["quantity"] > 0 for ln in lines):
            top_up = minimum["amount"] - subtotal
            net_by_class[minimum["tax_class"]] += top_up

        net_total = subtotal + top_up

        classes_present = set(ln["tax_class"] for ln in lines)
        if top_up > 0:
            classes_present.add(minimum["tax_class"])

        taxes = []
        tax_sum = 0
        for cls in sorted(classes_present):
            taxable = net_by_class.get(cls, 0)
            tax = _round_half_away(taxable * tax_rates[cls], 10000)
            taxes.append([cls, tax])
            tax_sum += tax

        total = net_total + tax_sum

        results_by_id[inv["id"]] = {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
            "_issued": inv["issued"],
            "_customer": inv["customer"],
            "_pos": len(results_by_id),
        }

    # Group by customer in customers order; within customer, newest issued first,
    # ties keep input order.
    order_index = {}
    for idx, inv in enumerate(invoices):
        order_index[inv["id"]] = idx

    output = []
    for c in customers:
        cid = c["id"]
        mine = [r for r in results_by_id.values() if r["_customer"] == cid]
        mine.sort(key=lambda r: (_neg_date_key(r["_issued"]), order_index[r["id"]]))
        for r in mine:
            output.append({
                "id": r["id"],
                "top_up": r["top_up"],
                "net": r["net"],
                "taxes": r["taxes"],
                "total": r["total"],
            })
    return output


def _neg_date_key(s):
    y, m, d = s.split("-")
    return -(int(y) * 10000 + int(m) * 100 + int(d))

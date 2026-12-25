from fractions import Fraction
import math


def _round_half_even(x):
    # Python's round() on Fraction rounds half to even and returns an int.
    return round(Fraction(x))


def _round_half_away(x):
    # Round to nearest, exact half goes away from zero.
    x = Fraction(x)
    sign = -1 if x < 0 else 1
    a = abs(x)
    return sign * math.floor(a + Fraction(1, 2))


def _tier_discount(tiers, volume):
    for t in tiers:
        up = t["up_to"]
        if up is None or volume <= up:
            return t["discount"]
    return 0


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    min_amount = minimum["amount"]
    min_class = minimum["tax_class"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}

    # Keep input order for same-day invoices: stable sort by date descending.
    by_customer = {}
    for inv in invoices:
        by_customer.setdefault(inv["customer"], []).append(inv)
    for cid in by_customer:
        by_customer[cid] = sorted(by_customer[cid], key=lambda i: i["issued"], reverse=True)

    result = []
    for cust in customers:
        cid = cust["id"]
        cdisc = cust_discount[cid]
        for inv in by_customer.get(cid, []):
            lines = inv["lines"]

            # Volume per product, credit lines excluded.
            volume = {}
            for ln in lines:
                if ln["quantity"] > 0:
                    volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

            has_positive = any(ln["quantity"] > 0 for ln in lines)

            subtotal = 0
            class_net = {}
            class_seen = set()
            for ln in lines:
                q = ln["quantity"]
                p = ln["unit_price"]
                tc = ln["tax_class"]
                gross = q * p
                if q > 0:
                    d = _tier_discount(tiers, volume[ln["product"]])
                    vd = _round_half_even(Fraction(gross * d, 10000))
                else:
                    vd = 0
                cd = _round_half_even(Fraction((gross - vd) * cdisc, 10000))
                net = gross - vd - cd
                subtotal += net
                class_net[tc] = class_net.get(tc, 0) + net
                class_seen.add(tc)

            top_up = 0
            if has_positive and subtotal < min_amount:
                top_up = min_amount - subtotal

            if top_up > 0:
                class_seen.add(min_class)
                class_net[min_class] = class_net.get(min_class, 0) + top_up

            taxes = []
            total_tax = 0
            for tc in sorted(class_seen):
                taxable = class_net.get(tc, 0)
                rate = tax_rates[tc]
                tax = _round_half_away(Fraction(taxable * rate, 10000))
                taxes.append([tc, int(tax)])
                total_tax += tax

            net_total = subtotal + top_up
            result.append({
                "id": inv["id"],
                "top_up": int(top_up),
                "net": int(net_total),
                "taxes": taxes,
                "total": int(net_total + total_tax),
            })
    return result

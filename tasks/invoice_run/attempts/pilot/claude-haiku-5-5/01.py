from fractions import Fraction
import math


def _round_half_even(fr):
    return int(round(fr))


def _round_half_away(fr):
    n = math.floor(abs(fr) + Fraction(1, 2))
    return int(n) if fr >= 0 else -int(n)


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}

    def tier_discount(volume):
        for t in tiers:
            up = t["up_to"]
            if up is None or volume <= up:
                return t["discount"]
        return 0

    results_by_customer = {}

    for inv in invoices:
        lines = inv["lines"]
        # volume per product over non-credit lines
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cd = cust_discount[inv["customer"]]
        subtotal = 0
        has_non_credit = False
        class_net = {}
        class_order = set()

        for ln in lines:
            q = ln["quantity"]
            price = ln["unit_price"]
            tc = ln["tax_class"]
            class_order.add(tc)
            gross = q * price
            if q > 0:
                has_non_credit = True
                vd_bp = tier_discount(volume[ln["product"]])
                vol_disc = _round_half_even(Fraction(gross * vd_bp, 10000))
            else:
                vol_disc = 0
            base = gross - vol_disc
            cust_disc = _round_half_even(Fraction(base * cd, 10000))
            net = gross - vol_disc - cust_disc
            subtotal += net
            class_net[tc] = class_net.get(tc, 0) + net

        top_up = 0
        if has_non_credit and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal

        mtc = minimum["tax_class"]
        if top_up > 0:
            class_order.add(mtc)
            class_net[mtc] = class_net.get(mtc, 0) + top_up

        taxes = []
        total_tax = 0
        for tc in sorted(class_order):
            taxable = class_net.get(tc, 0)
            tax = _round_half_away(Fraction(taxable * tax_rates[tc], 10000))
            taxes.append([tc, tax])
            total_tax += tax

        net_amount = subtotal + top_up
        out = {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_amount,
            "taxes": taxes,
            "total": net_amount + total_tax,
        }
        results_by_customer.setdefault(inv["customer"], []).append((inv["issued"], out))

    result = []
    for c in customers:
        lst = results_by_customer.get(c["id"], [])
        # stable sort: newest first, same-day keeps input order
        lst.sort(key=lambda x: x[0], reverse=True)
        for _, out in lst:
            result.append(out)
    return result

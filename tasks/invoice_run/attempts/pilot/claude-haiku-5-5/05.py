from fractions import Fraction
from datetime import date
import math


def _round_half_even(fr):
    # Fraction.__round__ with no ndigits uses banker's rounding
    return int(round(fr))


def _round_half_away(fr):
    sign = -1 if fr < 0 else 1
    a = abs(fr)
    return sign * int(math.floor(a + Fraction(1, 2)))


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    min_amount = minimum["amount"]
    min_class = minimum["tax_class"]

    def tier_bp(volume):
        for t in tiers:
            if t["up_to"] is None or volume <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    # Group invoices by customer
    by_customer = {}
    for inv in invoices:
        by_customer.setdefault(inv["customer"], []).append(inv)

    result = []
    for cust in customers:
        cid = cust["id"]
        if cid not in by_customer:
            continue
        cdisc = cust_discount[cid]
        group = by_customer[cid]
        # stable sort: newest first, same-day keeps input order
        group = sorted(group, key=lambda inv: -date.fromisoformat(inv["issued"]).toordinal())

        for inv in group:
            lines = inv["lines"]
            # volumes of non-credit lines per product
            volume = {}
            for ln in lines:
                if ln["quantity"] > 0:
                    volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

            nets = []  # (tax_class, net)
            has_positive = False
            subtotal = 0
            for ln in lines:
                q = ln["quantity"]
                p = ln["unit_price"]
                gross = q * p
                if q > 0:
                    has_positive = True
                    vbp = tier_bp(volume[ln["product"]])
                    vol_disc = _round_half_even(Fraction(gross * vbp, 10000))
                else:
                    vol_disc = 0
                base = gross - vol_disc
                cust_disc = _round_half_even(Fraction(base * cdisc, 10000))
                net = gross - vol_disc - cust_disc
                nets.append((ln["tax_class"], net))
                subtotal += net

            top_up = 0
            if has_positive and subtotal < min_amount:
                top_up = min_amount - subtotal

            # taxable per class
            taxable = {}
            for tc, net in nets:
                taxable[tc] = taxable.get(tc, 0) + net
            if top_up > 0:
                taxable[min_class] = taxable.get(min_class, 0) + top_up

            taxes = []
            tax_total = 0
            for tc in sorted(taxable.keys()):
                rate = tax_rates[tc]
                tax = _round_half_away(Fraction(taxable[tc] * rate, 10000))
                taxes.append([tc, int(tax)])
                tax_total += tax

            net_amt = subtotal + top_up
            total = net_amt + tax_total
            result.append({
                "id": inv["id"],
                "top_up": int(top_up),
                "net": int(net_amt),
                "taxes": taxes,
                "total": int(total),
            })

    return result

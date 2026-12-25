from fractions import Fraction
from collections import defaultdict
import math


def _round_half_even(f):
    # Fraction.__round__ with no argument rounds half to even.
    return int(round(f))


def _round_half_away(f):
    if f >= 0:
        return int(math.floor(f + Fraction(1, 2)))
    return -int(math.floor(-f + Fraction(1, 2)))


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    min_amount = int(minimum["amount"])
    min_class = minimum["tax_class"]

    cust_disc = {c["id"]: int(c["discount"]) for c in customers}

    def tier_rate(v):
        for t in tiers:
            up = t["up_to"]
            if up is None or v <= up:
                return int(t["discount"])
        return 0

    # Process invoices; compute results keyed by invoice id.
    results = {}
    for inv in invoices:
        cd_rate = cust_disc[inv["customer"]]
        lines = inv["lines"]

        vol = defaultdict(int)
        for ln in lines:
            q = int(ln["quantity"])
            if q > 0:
                vol[ln["product"]] += q

        class_net = defaultdict(int)
        subtotal = 0
        has_positive = False
        for ln in lines:
            q = int(ln["quantity"])
            p = int(ln["unit_price"])
            gross = q * p
            if q > 0:
                has_positive = True
                rate = tier_rate(vol[ln["product"]])
                vd = _round_half_even(Fraction(gross * rate, 10000))
            else:
                vd = 0
            base = gross - vd
            cd = _round_half_even(Fraction(base * cd_rate, 10000))
            net = gross - vd - cd
            subtotal += net
            class_net[ln["tax_class"]] += net

        top_up = 0
        if has_positive and subtotal < min_amount:
            top_up = min_amount - subtotal

        classes = set(class_net.keys())
        if top_up > 0:
            classes.add(min_class)

        taxes = []
        total_tax = 0
        for c in sorted(classes):
            taxable = class_net.get(c, 0)
            if c == min_class and top_up > 0:
                taxable += top_up
            rate = int(tax_rates[c])
            tax = _round_half_away(Fraction(taxable * rate, 10000))
            taxes.append([c, tax])
            total_tax += tax

        net_total = subtotal + top_up
        results[inv["id"]] = {
            "id": inv["id"],
            "top_up": int(top_up),
            "net": int(net_total),
            "taxes": taxes,
            "total": int(net_total + total_tax),
            "_issued": inv["issued"],
            "_customer": inv["customer"],
        }

    out = []
    for cust in customers:
        cid = cust["id"]
        mine = [inv for inv in invoices if inv["customer"] == cid]
        mine = sorted(mine, key=lambda i: i["issued"], reverse=True)
        for inv in mine:
            r = results[inv["id"]]
            out.append({
                "id": r["id"],
                "top_up": r["top_up"],
                "net": r["net"],
                "taxes": r["taxes"],
                "total": r["total"],
            })
    return out

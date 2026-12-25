from fractions import Fraction
from math import floor


def _round_half_even(f):
    return round(f)


def _round_half_away(f):
    if f >= 0:
        return floor(f + Fraction(1, 2))
    return -floor(-f + Fraction(1, 2))


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    min_amount = minimum["amount"]
    min_class = minimum["tax_class"]

    def tier_discount(volume):
        for t in tiers:
            if t["up_to"] is None or volume <= t["up_to"]:
                return t["discount"]
        return 0

    results_by_customer = {c["id"]: [] for c in customers}

    for inv in invoices:
        lines = inv["lines"]

        # Volume per product, credit lines (quantity < 0) excluded.
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        has_non_credit = any(ln["quantity"] > 0 for ln in lines)

        class_net = {}
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            if q > 0:
                vd_bp = tier_discount(volume[ln["product"]])
                vd = _round_half_even(Fraction(gross * vd_bp, 10000))
            else:
                vd = 0
            cd_bp = cust_discount[inv["customer"]]
            cd = _round_half_even(Fraction((gross - vd) * cd_bp, 10000))
            net = gross - vd - cd
            subtotal += net
            cls = ln["tax_class"]
            class_net[cls] = class_net.get(cls, 0) + net

        top_up = 0
        if has_non_credit and subtotal < min_amount:
            top_up = min_amount - subtotal

        if top_up > 0:
            class_net[min_class] = class_net.get(min_class, 0) + top_up

        taxes = []
        total_tax = 0
        for cls in sorted(class_net.keys()):
            taxable = class_net[cls]
            tax = _round_half_away(Fraction(taxable * tax_rates[cls], 10000))
            total_tax += tax
            taxes.append([cls, int(tax)])

        net_total = subtotal + top_up
        total = net_total + total_tax

        results_by_customer[inv["customer"]].append({
            "id": inv["id"],
            "top_up": int(top_up),
            "net": int(net_total),
            "taxes": taxes,
            "total": int(total),
            "_issued": inv["issued"],
        })

    out = []
    for c in customers:
        cid = c["id"]
        items = results_by_customer[cid]
        items_sorted = sorted(items, key=lambda x: x["_issued"], reverse=True)
        for it in items_sorted:
            it.pop("_issued", None)
            out.append(it)
    return out

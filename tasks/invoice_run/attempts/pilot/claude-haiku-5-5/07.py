from fractions import Fraction
import math


def _mul_round_half_even(amount, bp):
    # round(Fraction) uses round-half-to-even for exact halves
    return round(Fraction(amount * bp, 10000))


def _tax_round(amount, bp):
    # nearest cent, exact half away from zero
    q = Fraction(amount * bp, 10000)
    if q >= 0:
        return math.floor(q + Fraction(1, 2))
    return -math.floor(-q + Fraction(1, 2))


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
        return tiers[-1]["discount"]

    def process(inv):
        lines = inv["lines"]
        # volume per product, credit lines excluded
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cd = cust_discount[inv["customer"]]
        nets = []  # (tax_class, net, is_credit)
        all_credit = True
        for ln in lines:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            is_credit = q < 0
            if not is_credit:
                all_credit = False
                vd = _mul_round_half_even(gross, tier_discount(volume[ln["product"]]))
            else:
                vd = 0
            cdisc = _mul_round_half_even(gross - vd, cd)
            net = gross - vd - cdisc
            nets.append((ln["tax_class"], net))

        subtotal = sum(n for _, n in nets)
        top_up = 0
        if not all_credit and subtotal < min_amount:
            top_up = min_amount - subtotal

        class_net = {}
        for cls, n in nets:
            class_net[cls] = class_net.get(cls, 0) + n
        if top_up > 0:
            class_net[min_class] = class_net.get(min_class, 0) + top_up
            if min_class not in class_net or True:
                pass

        taxes = []
        for cls in sorted(class_net.keys()):
            taxable = class_net[cls]
            taxes.append([cls, _tax_round(taxable, tax_rates[cls])])

        net_total = subtotal + top_up
        total = net_total + sum(t for _, t in taxes)
        return {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
        }

    result = []
    for c in customers:
        mine = [i for i in invoices if i["customer"] == c["id"]]
        mine = sorted(mine, key=lambda i: i["issued"], reverse=True)
        for inv in mine:
            result.append(process(inv))
    return result

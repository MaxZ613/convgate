from fractions import Fraction
import datetime


def _round_half_even(n, d):
    # nearest integer to n/d, exact half goes to even; d > 0
    return round(Fraction(n, d))


def _round_half_away(n, d):
    # nearest integer to n/d, exact half goes away from zero; d > 0
    num = abs(n)
    q = (2 * num + d) // (2 * d)
    return q if n >= 0 else -q


def solve(data):
    cust_disc = {c["id"]: c["discount"] for c in data["customers"]}
    tiers = data["tiers"]
    rates = data["tax_rates"]
    mn = data["minimum"]
    min_amount = mn["amount"]
    min_class = mn["tax_class"]

    def tier_discount(v):
        for t in tiers:
            if t["up_to"] is None or v <= t["up_to"]:
                return t["discount"]
        return 0

    def process(inv):
        lines = inv["lines"]
        vol = {}
        for ln in lines:
            if ln["quantity"] > 0:
                vol[ln["product"]] = vol.get(ln["product"], 0) + ln["quantity"]
        cdisc = cust_disc[inv["customer"]]
        class_net = {}
        subtotal = 0
        has_positive = False
        for ln in lines:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            if q > 0:
                has_positive = True
                vd = _round_half_even(gross * tier_discount(vol[ln["product"]]), 10000)
            else:
                vd = 0
            cd = _round_half_even((gross - vd) * cdisc, 10000)
            net = gross - vd - cd
            cls = ln["tax_class"]
            class_net[cls] = class_net.get(cls, 0) + net
            subtotal += net

        top_up = 0
        if has_positive and subtotal < min_amount:
            top_up = min_amount - subtotal

        taxable = dict(class_net)
        if top_up > 0:
            taxable[min_class] = taxable.get(min_class, 0) + top_up

        taxes = []
        total_tax = 0
        for cls in sorted(taxable.keys()):
            tax = _round_half_away(taxable[cls] * rates[cls], 10000)
            taxes.append([cls, tax])
            total_tax += tax

        net_total = subtotal + top_up
        return {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": net_total + total_tax,
        }

    result = []
    for c in data["customers"]:
        cid = c["id"]
        invs = [i for i in data["invoices"] if i["customer"] == cid]
        # newest first; stable sort keeps input order for same-day invoices
        invs.sort(key=lambda i: -datetime.date.fromisoformat(i["issued"]).toordinal())
        for inv in invs:
            result.append(process(inv))
    return result

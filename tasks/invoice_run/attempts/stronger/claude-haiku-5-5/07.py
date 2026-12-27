from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict


def _round_half_even_bp(numer: int, denom: int) -> int:
    # rounds numer/denom to nearest int, exact half to even
    q, r = divmod(numer, denom)  # floor division
    # value = q + r/denom, 0 <= r < denom
    twice = 2 * r
    if twice > denom:
        q += 1
    elif twice == denom:
        if q % 2 != 0:
            q += 1
    return q


def _round_half_away(numer: int, denom: int) -> int:
    # rounds numer/denom to nearest int, exact half away from zero
    sign = -1 if numer < 0 else 1
    a = abs(numer)
    q, r = divmod(a, denom)
    if 2 * r >= denom:
        q += 1
    return sign * q


def _tier_discount(volume: int, tiers) -> int:
    lower = 0  # exclusive lower bound for the tier
    for t in tiers:
        up = t["up_to"]
        if up is None or volume <= up:
            return t["discount"]
        lower = up
    return tiers[-1]["discount"]


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    discount_of = {c["id"]: c["discount"] for c in customers}

    results_by_id = {}
    for inv in invoices:
        lines = inv["lines"]
        # volume per product, credit lines excluded
        volume = defaultdict(int)
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] += ln["quantity"]

        cust_disc = discount_of[inv["customer"]]

        net_lines = []  # (tax_class, net)
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vd_bp = _tier_discount(volume[ln["product"]], tiers)
                vol_disc = _round_half_even_bp(gross * vd_bp, 10000)
            else:
                vol_disc = 0
            after_vol = gross - vol_disc
            cust_amt = _round_half_even_bp(after_vol * cust_disc, 10000)
            net = gross - vol_disc - cust_amt
            net_lines.append((ln["tax_class"], net))
            subtotal += net

        top_up = 0
        if subtotal < minimum["amount"] and any(ln["quantity"] > 0 for ln in lines):
            top_up = minimum["amount"] - subtotal

        net_total = subtotal + top_up

        class_taxable = defaultdict(int)
        classes_present = set()
        for tc, net in net_lines:
            class_taxable[tc] += net
            classes_present.add(tc)
        if top_up > 0:
            class_taxable[minimum["tax_class"]] += top_up
            classes_present.add(minimum["tax_class"])

        taxes = []
        tax_sum = 0
        for tc in sorted(classes_present):
            tax = _round_half_away(class_taxable[tc] * tax_rates[tc], 10000)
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

    # group by customer in customers order; sort by issued desc, stable
    out = []
    for c in customers:
        cid = c["id"]
        cust_invoices = [inv for inv in invoices if inv["customer"] == cid]
        # newest first; stable sort keeps input order for same day
        cust_invoices_sorted = sorted(cust_invoices, key=lambda i: i["issued"], reverse=True)
        for inv in cust_invoices_sorted:
            out.append(results_by_id[inv["id"]])
    return out

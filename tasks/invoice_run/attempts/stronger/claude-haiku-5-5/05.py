from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict


def _round_half_even(numer, denom):
    # Round numer/denom (denom > 0) to nearest integer, half to even.
    q, r = divmod(numer, denom)
    twice = 2 * r
    if twice > denom:
        q += 1
    elif twice == denom:
        if q % 2 != 0:
            q += 1
    return q


def _round_half_away(numer, denom):
    # Round numer/denom to nearest integer, half away from zero.
    if denom < 0:
        numer, denom = -numer, -denom
    sign = -1 if numer < 0 else 1
    a = abs(numer)
    q, r = divmod(a, denom)
    if 2 * r >= denom:
        q += 1
    return sign * q


def _tier_discount(tiers, volume):
    for t in tiers:
        up = t["up_to"]
        if up is None or volume <= up:
            return t["discount"]
    return tiers[-1]["discount"]


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    cust_order = [c["id"] for c in customers]

    min_amount = minimum["amount"]
    min_class = minimum["tax_class"]

    results_by_customer = defaultdict(list)

    for idx, inv in enumerate(invoices):
        lines = inv["lines"]
        cdisc = cust_discount[inv["customer"]]

        # Volume per product, counting only non-credit lines' quantities? Spec:
        # sum of quantity over all lines naming the product, credit lines left out.
        volume = defaultdict(int)
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] += ln["quantity"]

        # Per-line net amounts
        line_nets = []
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vd_rate = _tier_discount(tiers, volume[ln["product"]])
                vol_disc = _round_half_even(gross * vd_rate, 10000)
            else:
                vol_disc = 0
            after_vol = gross - vol_disc
            cust_disc = _round_half_even(after_vol * cdisc, 10000)
            net = gross - vol_disc - cust_disc
            line_nets.append((ln["tax_class"], net))

        subtotal = sum(n for _, n in line_nets)
        top_up = 0
        if subtotal < min_amount and any(ln["quantity"] > 0 for ln in lines):
            top_up = min_amount - subtotal
        net_total = subtotal + top_up

        class_net = defaultdict(int)
        class_present = set()
        for tc, n in line_nets:
            class_net[tc] += n
            class_present.add(tc)
        if top_up > 0:
            class_net[min_class] += top_up
            class_present.add(min_class)

        taxes = []
        tax_sum = 0
        for tc in sorted(class_present):
            taxable = class_net[tc]
            tax = _round_half_away(taxable * tax_rates[tc], 10000)
            taxes.append([tc, tax])
            tax_sum += tax

        total = net_total + tax_sum
        results_by_customer[inv["customer"]].append(
            (inv["issued"], idx, {
                "id": inv["id"],
                "top_up": top_up,
                "net": net_total,
                "taxes": taxes,
                "total": total,
            })
        )

    out = []
    for cid in cust_order:
        items = results_by_customer.get(cid, [])
        # newest first; same day keeps input order
        items.sort(key=lambda t: (t[0], -t[1]))
        items.sort(key=lambda t: t[0], reverse=True)
        # Stable ordering: reverse sort by date keeps stable for equal dates only
        # if we reorder by index ascending within same date.
        grouped = defaultdict(list)
        for date, idx, obj in items:
            grouped[date].append(obj)
        for date in sorted(grouped.keys(), reverse=True):
            out.extend(grouped[date])
    return out

from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict


def _round_half_even(numer: int, denom: int) -> int:
    # Round numer/denom to nearest integer, exact half to even.
    q, r = divmod(numer, denom)  # denom > 0
    twice = 2 * r
    if twice > denom:
        q += 1
    elif twice == denom:
        if q % 2 != 0:
            q += 1
    return q


def _round_half_away(numer: int, denom: int) -> int:
    # Round numer/denom to nearest integer, exact half away from zero.
    if denom < 0:
        numer, denom = -numer, -denom
    sign = -1 if numer < 0 else 1
    a = abs(numer)
    q, r = divmod(a, denom)
    if 2 * r >= denom:
        q += 1
    return sign * q


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    cust_order = [c["id"] for c in customers]

    def tier_discount(volume: int) -> int:
        # Tiers cover (prev_up_to, up_to]; last tier has no upper bound.
        prev = None  # lower bound exclusive; None means -infinity
        for t in tiers:
            up = t["up_to"]
            if up is None:
                return t["discount"]
            if volume <= up and (prev is None or volume > prev):
                return t["discount"]
            prev = up
        return tiers[-1]["discount"]

    results_by_customer = defaultdict(list)

    for inv in invoices:
        lines = inv["lines"]

        # Volume per product, credit lines excluded.
        volume = defaultdict(int)
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] += ln["quantity"]

        cdisc = cust_discount[inv["customer"]]

        net_lines = []  # (tax_class, net)
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vd_rate = tier_discount(volume[ln["product"]])
                # volume discount = gross * rate / 10000
                vd = _round_half_even(gross * vd_rate, 10000)
            else:
                vd = 0
            rest = gross - vd
            cd = _round_half_even(rest * cdisc, 10000)
            net = gross - vd - cd
            net_lines.append((ln["tax_class"], net))
            subtotal += net

        top_up = 0
        only_credit = all(ln["quantity"] < 0 for ln in lines)
        if not only_credit and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal

        net_total = subtotal + top_up

        taxable = defaultdict(int)
        classes = set()
        for tc, net in net_lines:
            taxable[tc] += net
            classes.add(tc)
        if top_up > 0:
            taxable[minimum["tax_class"]] += top_up
            classes.add(minimum["tax_class"])

        taxes = []
        tax_sum = 0
        for tc in sorted(classes, key=lambda s: [(0 if ch.isdigit() else 1, ch) for ch in s]):
            rate = tax_rates[tc]
            tax = _round_half_away(taxable[tc] * rate, 10000)
            taxes.append([tc, tax])
            tax_sum += tax

        total = net_total + tax_sum

        results_by_customer[inv["customer"]].append({
            "_issued": inv["issued"],
            "_idx": len(results_by_customer[inv["customer"]]),
            "_seq": inv["_seq"] if "_seq" in inv else None,
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
        })

    out = []
    for cid in cust_order:
        items = results_by_customer.get(cid, [])
        # Newest first; same-day keep input order (stable sort on negated date
        # would reverse ties, so sort by date descending with stable grouping).
        items_sorted = sorted(items, key=lambda x: x["_issued"], reverse=True)
        # Python's sort with reverse=True keeps stability for equal keys in
        # original order, which is the required behavior.
        for it in items_sorted:
            out.append({
                "id": it["id"],
                "top_up": it["top_up"],
                "net": it["net"],
                "taxes": it["taxes"],
                "total": it["total"],
            })
    return out

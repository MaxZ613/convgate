from datetime import date
from fractions import Fraction


def _round_half_even(x: Fraction) -> int:
    # x is a Fraction; round to nearest integer, ties to even
    n = x.numerator
    d = x.denominator
    q, r = divmod(n, d)  # floor division; r in [0, d)
    twice = 2 * r
    if twice < d:
        return q
    if twice > d:
        return q + 1
    # exact half
    return q if q % 2 == 0 else q + 1


def _round_half_away(x: Fraction) -> int:
    # round to nearest, ties away from zero
    if x >= 0:
        n, d = x.numerator, x.denominator
        q, r = divmod(n, d)
        twice = 2 * r
        if twice >= d:
            return q + 1
        return q
    else:
        return -_round_half_away(-x)


def _volume_discount_bps(tiers, volume):
    # volume may be <= 0 or any integer; tiers increasing by up_to, last is None
    lower = None  # exclusive lower bound (None means -infinity)
    for tier in tiers:
        up = tier["up_to"]
        in_low = (lower is None) or (volume > lower)
        in_high = (up is None) or (volume <= up)
        if in_low and in_high:
            return tier["discount"]
        lower = up
    # Fallback (should not happen with a proper table)
    return tiers[-1]["discount"]


def _tax_sort_key(cls):
    # digits before letters: ASCII order already places digits (48-57) before letters (97-122)
    return cls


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

    # Volumes per invoice per product (credit lines excluded)
    results_by_id = {}
    inv_info = []

    for idx, inv in enumerate(invoices):
        lines = inv["lines"]
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cdisc = cust_discount[inv["customer"]]

        subtotal = 0
        class_net = {}  # tax class -> sum of net amounts
        for ln in lines:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            if q > 0:
                vbps = _volume_discount_bps(tiers, volume[ln["product"]])
                vdisc = _round_half_even(Fraction(gross * vbps, 10000))
            else:
                vdisc = 0
            after_vol = gross - vdisc
            cd = _round_half_even(Fraction(after_vol * cdisc, 10000))
            net = gross - vdisc - cd
            subtotal += net
            cls = ln["tax_class"]
            class_net[cls] = class_net.get(cls, 0) + net

        has_positive = any(ln["quantity"] > 0 for ln in lines)
        # Credit-only invoices get no top-up
        if has_positive and subtotal < min_amount:
            top_up = min_amount - subtotal
        else:
            top_up = 0

        if top_up > 0:
            class_net[min_class] = class_net.get(min_class, 0) + top_up

        net_total = subtotal + top_up

        taxes = []
        total_tax = 0
        for cls in sorted(class_net.keys(), key=_tax_sort_key):
            rate = tax_rates[cls]
            tax = _round_half_away(Fraction(class_net[cls] * rate, 10000))
            taxes.append([cls, tax])
            total_tax += tax

        total = net_total + total_tax

        info = {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": total,
        }
        results_by_id[inv["id"]] = info
        inv_info.append((inv["customer"], inv["issued"], idx, inv["id"]))

    output = []
    for cid in cust_order:
        mine = [t for t in inv_info if t[0] == cid]
        # newest first by issued date; same day keep input order (stable)
        mine.sort(key=lambda t: t[2])  # input order first
        mine.sort(key=lambda t: date.fromisoformat(t[1]), reverse=True)
        # Python's sort with reverse=True keeps stability for equal keys
        for t in mine:
            output.append(results_by_id[t[3]])

    return output

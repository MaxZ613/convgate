from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from collections import defaultdict


def _round_half_even_bp(numer: int, denom: int = 10000) -> int:
    # Round numer/denom to nearest integer, exact half to even.
    q, r = divmod(numer, denom)
    # numer = q*denom + r, 0 <= r < denom (denom > 0)
    twice = 2 * r
    if twice > denom:
        q += 1
    elif twice == denom:
        if q % 2 != 0:
            q += 1
    return q


def _round_half_away(numer: int, denom: int = 10000) -> int:
    # Round numer/denom to nearest integer, exact half away from zero.
    if numer >= 0:
        q, r = divmod(numer, denom)
        if 2 * r >= denom:
            q += 1
        return q
    else:
        q, r = divmod(-numer, denom)
        if 2 * r >= denom:
            q += 1
        return -q


def _tier_discount(volume: int, tiers) -> int:
    lower = 0  # exclusive lower bound
    for t in tiers:
        up = t["up_to"]
        if up is None:
            return t["discount"]
        if lower < volume <= up:
            return t["discount"]
        lower = up
    # volume beyond all bounded tiers (should not happen given last is null)
    return tiers[-1]["discount"]


def _tier_for(volume: int, tiers) -> int:
    # Volumes <= 0 fall in the first tier (lower bound 0 exclusive means
    # volume of 0 or below belongs to the first tier as well).
    for t in tiers:
        up = t["up_to"]
        if up is None or volume <= up:
            return t["discount"]
    return tiers[-1]["discount"]


def _sort_key_tax(cls: str):
    # digits before letters, alphabetical otherwise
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

    results_by_customer = defaultdict(list)

    for inv in invoices:
        lines = inv["lines"]
        cdisc = cust_discount[inv["customer"]]

        # Volume per product, excluding credit lines (quantity < 0).
        volume = defaultdict(int)
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] += ln["quantity"]

        net_by_class = defaultdict(int)
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vdisc_bp = _tier_for(volume[ln["product"]], tiers)
                vdisc = _round_half_even_bp(gross * vdisc_bp)
            else:
                vdisc = 0
            after_v = gross - vdisc
            cd = _round_half_even_bp(after_v * cdisc)
            net = gross - vdisc - cd
            net_by_class[ln["tax_class"]] += net
            subtotal += net

        top_up = 0
        if subtotal < min_amount and any(ln["quantity"] > 0 for ln in lines):
            top_up = min_amount - subtotal
        if top_up:
            net_by_class[min_class] += top_up

        net = subtotal + top_up

        classes = set(ln["tax_class"] for ln in lines)
        if top_up > 0:
            classes.add(min_class)

        taxes = []
        total_tax = 0
        for cls in sorted(classes):
            taxable = net_by_class[cls]
            tax = _round_half_away(taxable * tax_rates[cls])
            taxes.append([cls, tax])
            total_tax += tax

        total = net + total_tax

        results_by_customer[inv["customer"]].append({
            "_issued": inv["issued"],
            "_idx": len(results_by_customer[inv["customer"]]),
            "_seq": id(inv),
            "out": {
                "id": inv["id"],
                "top_up": int(top_up),
                "net": int(net),
                "taxes": taxes,
                "total": int(total),
            },
        })

    output = []
    for cid in cust_order:
        entries = results_by_customer.get(cid, [])
        # Newest first; same-day invoices keep input order (stable sort on
        # reverse-by-date only, so use a two-pass approach).
        entries_sorted = sorted(entries, key=lambda e: e["_issued"], reverse=True)
        # Python's sort with reverse=True preserves original order for equal
        # keys, so same-day invoices keep input order.
        for e in entries_sorted:
            output.append(e["out"])
    return output

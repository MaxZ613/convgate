from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def _round_half_even(numer, denom):
    """Round numer/denom (denom > 0) to nearest int, ties to even."""
    q = Decimal(numer) / Decimal(denom)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def _round_half_away(numer, denom):
    """Round numer/denom (denom > 0) to nearest int, ties away from zero."""
    q = Decimal(numer) / Decimal(denom)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _tier_discount(tiers, volume):
    # Tier covers volumes above previous up_to, up to and including its up_to.
    prev = None
    for t in tiers:
        up = t["up_to"]
        if up is None:
            return t["discount"]
        if volume <= up:
            return t["discount"]
        prev = up
    return tiers[-1]["discount"]


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    cust_order = [c["id"] for c in customers]

    results_by_invoice = {}

    for inv in invoices:
        lines = inv["lines"]

        # Volume per product, credit lines excluded.
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cd = cust_discount[inv["customer"]]

        net_by_class = {}
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vd_rate = _tier_discount(tiers, volume[ln["product"]])
                vd = _round_half_even(gross * vd_rate, 10000)
            else:
                vd = 0
            cdisc = _round_half_even((gross - vd) * cd, 10000)
            net = gross - vd - cdisc
            subtotal += net
            net_by_class[ln["tax_class"]] = net_by_class.get(ln["tax_class"], 0) + net

        top_up = 0
        has_positive = any(ln["quantity"] > 0 for ln in lines)
        if has_positive and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal

        if top_up > 0:
            mc = minimum["tax_class"]
            net_by_class[mc] = net_by_class.get(mc, 0) + top_up

        net_total = subtotal + top_up

        taxes = []
        tax_sum = 0
        for cls in sorted(net_by_class.keys()):
            taxable = net_by_class[cls]
            tax = _round_half_away(taxable * tax_rates[cls], 10000)
            taxes.append([cls, tax])
            tax_sum += tax

        results_by_invoice[inv["id"]] = {
            "id": inv["id"],
            "top_up": top_up,
            "net": net_total,
            "taxes": taxes,
            "total": net_total + tax_sum,
            "_issued": inv["issued"],
            "_customer": inv["customer"],
            "_index": len(results_by_invoice),
        }

    # Group by customer order, then issued date newest first, stable on input order.
    input_index = {inv["id"]: i for i, inv in enumerate(invoices)}
    out = []
    for cid in cust_order:
        mine = [r for r in results_by_invoice.values() if r["_customer"] == cid]
        mine.sort(key=lambda r: (-date.fromisoformat(r["_issued"]).toordinal(),
                                 input_index[r["id"]]))
        for r in mine:
            out.append({
                "id": r["id"],
                "top_up": r["top_up"],
                "net": r["net"],
                "taxes": r["taxes"],
                "total": r["total"],
            })
    return out

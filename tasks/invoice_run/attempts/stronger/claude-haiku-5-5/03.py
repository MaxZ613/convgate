from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from datetime import date


def _round_half_even_div(num, den):
    # num/den rounded to nearest integer, exact half to even
    q = Decimal(num) / Decimal(den)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def _round_half_away(num, den):
    # num/den rounded to nearest integer, exact half away from zero
    q = Decimal(num) / Decimal(den)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_UP)) if q >= 0 else -int(
        (-q).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    )


def _tier_discount(tiers, volume):
    # tiers in increasing up_to order, last has up_to None
    lower = 0  # exclusive lower bound
    for t in tiers:
        up = t["up_to"]
        if up is None or volume <= up:
            return t["discount"]
        lower = up
    return 0


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    cust_order = [c["id"] for c in customers]

    results_by_invoice = {}
    invoice_meta = {}

    for inv in invoices:
        lines = inv["lines"]
        # volume per product, credit lines excluded
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        net_lines = []  # (tax_class, net)
        subtotal = 0
        for ln in lines:
            q = ln["quantity"]
            p = ln["unit_price"]
            gross = q * p
            if q > 0:
                vd_rate = _tier_discount(tiers, volume[ln["product"]])
                vol_disc = _round_half_even_div(gross * vd_rate, 10000)
            else:
                vol_disc = 0
            after_vol = gross - vol_disc
            cd_rate = cust_discount[inv["customer"]]
            cust_disc = _round_half_even_div(after_vol * cd_rate, 10000)
            net = gross - vol_disc - cust_disc
            net_lines.append((ln["tax_class"], net))
            subtotal += net

        has_positive = any(ln["quantity"] > 0 for ln in lines)
        top_up = 0
        if has_positive and subtotal < minimum["amount"]:
            top_up = minimum["amount"] - subtotal

        net_total = subtotal + top_up

        taxable = {}
        present = set()
        for tc, net in net_lines:
            present.add(tc)
            taxable[tc] = taxable.get(tc, 0) + net
        if top_up > 0:
            present.add(minimum["tax_class"])
            taxable[minimum["tax_class"]] = taxable.get(minimum["tax_class"], 0) + top_up

        taxes = []
        tax_sum = 0
        for tc in sorted(present):
            amt = taxable.get(tc, 0)
            tax = _round_half_away(amt * tax_rates[tc], 10000)
            taxes.append([tc, tax])
            tax_sum += tax

        total = net_total + tax_sum
        results_by_invoice[inv["id"]] = {
            "id": inv["id"],
            "top_up": int(top_up),
            "net": int(net_total),
            "taxes": taxes,
            "total": int(total),
        }
        invoice_meta[inv["id"]] = (inv["customer"], inv["issued"])

    output = []
    for cid in cust_order:
        mine = [iid for iid, (cust, _) in invoice_meta.items() if cust == cid]
        # newest first; stable sort keeps input order for same-day invoices
        mine.sort(key=lambda iid: date.fromisoformat(invoice_meta[iid][1]), reverse=True)
        for iid in mine:
            output.append(results_by_invoice[iid])
    return output

from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def _round_half_even(numer: int, denom: int) -> int:
    # numer/denom rounded to nearest integer, exact half to even
    q = Decimal(numer) / Decimal(denom)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def _round_half_away(numer: int, denom: int) -> int:
    # numer/denom rounded to nearest integer, exact half away from zero
    q = Decimal(numer) / Decimal(denom)
    return int(q.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    cust_order = [c["id"] for c in customers]

    def tier_discount(volume: int) -> int:
        lo = 0  # exclusive lower bound
        for t in tiers:
            up = t["up_to"]
            if up is None or volume <= up:
                return t["discount"]
            lo = up
        return tiers[-1]["discount"]

    results = {}
    for inv in invoices:
        lines = inv["lines"]
        # total volume per product (credit lines excluded)
        volume = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volume[ln["product"]] = volume.get(ln["product"], 0) + ln["quantity"]

        cdisc = cust_discount[inv["customer"]]
        net_lines = []  # (tax_class, net)
        for ln in lines:
            q = ln["quantity"]
            gross = q * ln["unit_price"]
            if q > 0:
                vd_rate = tier_discount(volume[ln["product"]])
                vol_disc = _round_half_even(gross * vd_rate, 10000)
            else:
                vol_disc = 0
            after_vol = gross - vol_disc
            cust_disc = _round_half_even(after_vol * cdisc, 10000)
            net = gross - vol_disc - cust_disc
            net_lines.append((ln["tax_class"], net))

        subtotal = sum(n for _, n in net_lines)
        top_up = 0
        if subtotal < minimum["amount"] and any(ln["quantity"] > 0 for ln in lines):
            top_up = minimum["amount"] - subtotal
        net_total = subtotal + top_up

        taxable = {}
        present = set()
        for cls, n in net_lines:
            present.add(cls)
            taxable[cls] = taxable.get(cls, 0) + n
        if top_up > 0:
            present.add(minimum["tax_class"])
            taxable[minimum["tax_class"]] = taxable.get(minimum["tax_class"], 0) + top_up

        taxes = []
        tax_sum = 0
        for cls in sorted(present):
            t = _round_half_away(taxable.get(cls, 0) * tax_rates[cls], 10000)
            taxes.append([cls, t])
            tax_sum += t

        results[inv["id"]] = {
            "id": inv["id"],
            "top_up": int(top_up),
            "net": int(net_total),
            "taxes": taxes,
            "total": int(net_total + tax_sum),
            "_issued": inv["issued"],
            "_cust": inv["customer"],
        }

    out = []
    for cid in cust_order:
        mine = [(i, inv) for i, inv in enumerate(invoices) if inv["customer"] == cid]
        mine.sort(key=lambda p: (date.fromisoformat(p[1]["issued"]) * -1 if False else 0, 0))
        # sort by issued descending, stable on input order for equal dates
        mine.sort(key=lambda p: p[1]["issued"], reverse=True)
        # Python's sort with reverse=True keeps stability for equal keys in original order
        for _, inv in mine:
            r = results[inv["id"]]
            out.append({
                "id": r["id"],
                "top_up": r["top_up"],
                "net": r["net"],
                "taxes": r["taxes"],
                "total": r["total"],
            })
    return out

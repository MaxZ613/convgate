import json
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

def round_half_even_cents(x):
    # x is a Decimal representing cents (fractional)
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def round_half_away_from_zero(x):
    if x >= 0:
        return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    else:
        return -int((-x).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    cust_discount = {c["id"]: c["discount"] for c in customers}
    cust_order = {c["id"]: i for i, c in enumerate(customers)}

    def tier_discount(volume):
        # volume is abs sum of quantities (non-credit)
        for t in tiers:
            if t["up_to"] is None or volume <= t["up_to"]:
                return t["discount"]
        return tiers[-1]["discount"]

    results = []

    for inv in invoices:
        inv_id = inv["id"]
        cust = inv["customer"]
        issued = inv["issued"]
        lines = inv["lines"]
        c_disc = cust_discount[cust]

        # compute volume per product (non-credit lines only)
        volumes = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volumes[ln["product"]] = volumes.get(ln["product"], 0) + ln["quantity"]

        tax_totals = {}  # tax_class -> Decimal sum of net amounts
        net_total = 0

        has_non_credit = any(ln["quantity"] > 0 for ln in lines)

        for ln in lines:
            qty = ln["quantity"]
            price = ln["unit_price"]
            tclass = ln["tax_class"]
            gross = qty * price  # integer cents

            if qty > 0:
                vol = volumes.get(ln["product"], 0)
                vd_bp = tier_discount(vol)
            else:
                vd_bp = 0

            gross_dec = Decimal(gross)

            # volume discount amount, rounded
            vol_disc_raw = gross_dec * Decimal(vd_bp) / Decimal(10000)
            vol_disc = round_half_even_cents(vol_disc_raw)

            remaining = gross_dec - Decimal(vol_disc)

            cust_disc_raw = remaining * Decimal(c_disc) / Decimal(10000)
            cust_disc = round_half_even_cents(cust_disc_raw)

            net_amount = gross - vol_disc - cust_disc

            net_total += net_amount

            tax_totals[tclass] = tax_totals.get(tclass, Decimal(0)) + Decimal(net_amount)

        # minimum charge / top-up
        top_up = 0
        if has_non_credit:
            if net_total < minimum["amount"]:
                top_up = minimum["amount"] - net_total
        # if only credit lines, no top-up (has_non_credit False means no top-up)

        if top_up > 0:
            tclass = minimum["tax_class"]
            tax_totals[tclass] = tax_totals.get(tclass, Decimal(0)) + Decimal(top_up)

        net = net_total + top_up

        # compute taxes
        taxes = []
        for tclass in sorted(tax_totals.keys()):
            taxable = tax_totals[tclass]
            rate = tax_rates[tclass]
            tax_raw = taxable * Decimal(rate) / Decimal(10000)
            tax_val = round_half_away_from_zero(tax_raw)
            taxes.append([tclass, tax_val])

        total = net + sum(t[1] for t in taxes)

        results.append({
            "id": inv_id,
            "top_up": top_up,
            "net": net,
            "taxes": taxes,
            "total": total,
            "_cust_order": cust_order[cust],
            "_issued": issued,
        })

    # sort: by customer order, then by issued date descending, stable for same date (preserve input order)
    # need stable sort preserving original input order for ties
    indexed = list(enumerate(results))
    indexed.sort(key=lambda x: (x[1]["_cust_order"], x[0]))  # stable base by original order within customer
    # now sort by issued descending, stable (so same date keeps above order which is input order)
    indexed.sort(key=lambda x: (x[1]["_cust_order"],), )
    
    # Proper approach: group by customer order first (stable), then within that stable sort by issued desc
    final = sorted(results, key=lambda r: r["_cust_order"])
    # now need stable sort by issued descending within same cust_order group
    # Python's sort is stable, so sort by (-not applicable for strings) using a trick:
    # sort by issued descending while preserving original relative order for same date & customer
    # Do this with index-based stable sort
    
    combined = list(enumerate(results))
    # First stable sort by original index (already in order)
    # Sort by issued date descending - stable sort preserves ties in current order
    combined.sort(key=lambda x: x[1]["_issued"], reverse=True)
    # Then stable sort by customer order
    combined.sort(key=lambda x: x[1]["_cust_order"])

    final_results = []
    for idx, r in combined:
        final_results.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })

    return final_results

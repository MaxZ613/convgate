from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

def round_half_even_cents(x: Decimal) -> int:
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def round_half_away_from_zero(x: Decimal) -> int:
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

    def tier_discount_for_volume(vol):
        # tiers ordered increasing up_to, last is None (no bound)
        prev_up_to = 0
        for t in tiers:
            up_to = t["up_to"]
            if up_to is None:
                return t["discount"]
            if vol <= up_to:
                return t["discount"]
            prev_up_to = up_to
        return tiers[-1]["discount"]

    results = []

    for inv in invoices:
        cust_id = inv["customer"]
        c_disc = cust_discount[cust_id]
        lines = inv["lines"]

        # compute volume per product (sum of quantity over non-credit lines)
        volumes = {}
        for ln in lines:
            if ln["quantity"] > 0:
                volumes[ln["product"]] = volumes.get(ln["product"], 0) + ln["quantity"]

        tax_sums = {}  # tax_class -> Decimal sum of net amounts
        total_net = Decimal(0)

        has_non_credit = False

        for ln in lines:
            qty = ln["quantity"]
            price = ln["unit_price"]
            tclass = ln["tax_class"]
            gross = Decimal(qty) * Decimal(price)

            if qty > 0:
                has_non_credit = True
                vol = volumes[ln["product"]]
                v_disc_rate = tier_discount_for_volume(vol)
                v_disc_amt = gross * Decimal(v_disc_rate) / Decimal(10000)
                v_disc = round_half_even_cents(v_disc_amt)
            else:
                v_disc = 0

            remainder = gross - Decimal(v_disc)
            c_disc_amt = remainder * Decimal(c_disc) / Decimal(10000)
            c_disc_rounded = round_half_even_cents(c_disc_amt)

            net = gross - Decimal(v_disc) - Decimal(c_disc_rounded)

            total_net += net
            tax_sums[tclass] = tax_sums.get(tclass, Decimal(0)) + net

        subtotal = total_net
        top_up = 0
        if has_non_credit and subtotal < Decimal(minimum["amount"]):
            top_up = int(Decimal(minimum["amount"]) - subtotal)
            mclass = minimum["tax_class"]
            tax_sums[mclass] = tax_sums.get(mclass, Decimal(0)) + Decimal(top_up)

        net_total = subtotal + Decimal(top_up)

        # compute taxes
        taxes_list = []
        for tclass in sorted(tax_sums.keys()):
            rate = tax_rates[tclass]
            taxable = tax_sums[tclass]
            tax_amt = taxable * Decimal(rate) / Decimal(10000)
            tax_val = round_half_away_from_zero(tax_amt)
            taxes_list.append([tclass, tax_val])

        total = net_total + Decimal(sum(t[1] for t in taxes_list))

        results.append({
            "id": inv["id"],
            "top_up": top_up,
            "net": int(net_total),
            "taxes": taxes_list,
            "total": int(total),
            "_customer": cust_id,
            "_issued": inv["issued"],
        })

    # sort: by customer order, then by issued date descending, stable for original order
    indexed = list(enumerate(results))
    def sort_key(item):
        idx, r = item
        return (cust_order[r["_customer"]],)
    
    # We need: group by customer in customers order; within group, by issued desc, ties keep input order
    # Use stable sort twice: first by original index (already in order), then by issued desc (stable), then by customer order (stable)
    
    indexed.sort(key=lambda item: item[0])  # original order
    indexed.sort(key=lambda item: item[1]["_issued"], reverse=True)
    indexed.sort(key=lambda item: cust_order[item[1]["_customer"]])

    final = []
    for idx, r in indexed:
        final.append({
            "id": r["id"],
            "top_up": r["top_up"],
            "net": r["net"],
            "taxes": r["taxes"],
            "total": r["total"],
        })

    return final

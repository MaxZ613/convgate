from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP


def solve(data):
    customers = data["customers"]
    tiers = data["tiers"]
    tax_rates = data["tax_rates"]
    minimum = data["minimum"]
    invoices = data["invoices"]

    customer_discount = {c["id"]: c["discount"] for c in customers}

    def round_half_even_cents(x):
        # x is a Decimal representing cents (possibly fractional)
        return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))

    def round_half_up_cents(x):
        return int(x.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    def tier_discount_for_volume(vol):
        prev_up_to = 0
        for t in tiers:
            up_to = t["up_to"]
            if up_to is None:
                return t["discount"]
            if vol <= up_to:
                return t["discount"]
            prev_up_to = up_to
        # should not reach here
        return tiers[-1]["discount"]

    # group invoices by customer
    invoices_by_customer = {c["id"]: [] for c in customers}
    for inv in invoices:
        invoices_by_customer[inv["customer"]].append(inv)

    result = []

    for cust in customers:
        cust_id = cust["id"]
        cust_disc = cust_id and customer_discount[cust_id]
        cust_disc = customer_discount[cust_id]
        cust_invoices = invoices_by_customer[cust_id]

        # sort by issued date descending (newest first), stable for ties (keep input order)
        indexed = list(enumerate(cust_invoices))
        indexed.sort(key=lambda p: p[1]["issued"], reverse=True)
        # Python's sort is stable; reverse=True on ascending issued then reverses order
        # but we need ties to keep original order (not reversed). Use a trick:
        # sort by (issued) descending but for same issued, ascending original index.
        indexed = list(enumerate(cust_invoices))
        indexed.sort(key=lambda p: (p[1]["issued"], -p[0]))
        indexed.reverse()
        # Now this gives descending issued, and for same issued, ascending original index
        sorted_invoices = [inv for _, inv in indexed]

        for inv in sorted_invoices:
            lines = inv["lines"]

            # compute volume per product (non-credit lines only)
            volumes = {}
            for ln in lines:
                if ln["quantity"] > 0:
                    volumes[ln["product"]] = volumes.get(ln["product"], 0) + ln["quantity"]

            net_total = 0
            tax_class_amounts = {}  # tax_class -> Decimal sum of net amounts

            any_non_credit = False

            for ln in lines:
                qty = ln["quantity"]
                price = ln["unit_price"]
                tclass = ln["tax_class"]
                gross = qty * price

                if qty < 0:
                    # credit line - no volume discount
                    vol_disc_amt = Decimal(0)
                    remaining = Decimal(gross)
                else:
                    any_non_credit = True
                    vol = volumes.get(ln["product"], 0)
                    disc_bp = tier_discount_for_volume(vol)
                    raw_vol_disc = Decimal(gross) * Decimal(disc_bp) / Decimal(10000)
                    vol_disc_amt = round_half_even_cents(raw_vol_disc)
                    vol_disc_amt = Decimal(vol_disc_amt)
                    remaining = Decimal(gross) - vol_disc_amt

                # customer discount on remaining
                raw_cust_disc = remaining * Decimal(cust_disc) / Decimal(10000)
                cust_disc_amt = round_half_even_cents(raw_cust_disc)
                cust_disc_amt = Decimal(cust_disc_amt)

                net_amount = remaining - cust_disc_amt
                net_amount_int = int(net_amount)  # should already be integer

                net_total += net_amount_int

                tax_class_amounts[tclass] = tax_class_amounts.get(tclass, Decimal(0)) + Decimal(net_amount_int)

            # minimum charge
            top_up = 0
            if any_non_credit:
                if net_total < minimum["amount"]:
                    top_up = minimum["amount"] - net_total
            # if only credit lines (no non-credit lines), no top-up regardless

            if top_up > 0:
                mclass = minimum["tax_class"]
                tax_class_amounts[mclass] = tax_class_amounts.get(mclass, Decimal(0)) + Decimal(top_up)

            net = net_total + top_up

            # compute taxes
            taxes = []
            for tclass in sorted(tax_class_amounts.keys()):
                amt = tax_class_amounts[tclass]
                rate = tax_rates[tclass]
                raw_tax = amt * Decimal(rate) / Decimal(10000)
                tax_val = round_half_up_cents(raw_tax)
                taxes.append([tclass, tax_val])

            total = net + sum(t[1] for t in taxes)

            result.append({
                "id": inv["id"],
                "top_up": top_up,
                "net": net,
                "taxes": taxes,
                "total": total
            })

    return result

from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

def round_half_even_cents(x):
    # x is a Decimal possibly fractional cents - but here x is already in cents, exact
    return int(x.quantize(Decimal('1'), rounding=ROUND_HALF_EVEN))

def round_half_up_abs(x):
    # round half away from zero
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

    min_amount = minimum["amount"]
    min_tax_class = minimum["tax_class"]

    # group invoices by customer
    by_customer = {c["id"]: [] for c in customers}
    for idx, inv in enumerate(invoices):
        by_customer[inv["customer"]].append((idx, inv))

    def get_tier_discount(volume):
        # tiers in increasing order of up_to, last has up_to None
        prev_up_to = 0
        for tier in tiers:
            up_to = tier["up_to"]
            if up_to is None:
                return tier["discount"]
            if volume <= up_to:
                return tier["discount"]
            prev_up_to = up_to
        # shouldn't reach here
        return tiers[-1]["discount"]

    result = []

    for cust in customers:
        cid = cust["id"]
        own_discount = cust["discount"]
        inv_list = by_customer[cid]
        # sort by issued desc, then original order (stable)
        inv_list_sorted = sorted(inv_list, key=lambda x: x[1]["issued"], reverse=True)
        # need stable sort for same date keeping original order; Python's sort is stable
        # but reverse=True on date string will also reverse ties. Need to handle carefully.
        # Instead: sort by (-date_as_sortable) won't work directly with strings for reverse.
        # Let's do it properly: sort by issued ascending with index, then reverse only date order.
        
        # Redo: sort by (issued) descending, stable so equal issued keep original relative order
        # Python's sort is stable, but when we reverse via key reversal using negative sorting on strings
        # we need a trick. We can sort by issued string descending using a key, and keep index ascending
        # for ties by using a stable sort with custom comparator-like key.
        
        # Use: sort by issued descending (using reverse=True) - this IS stable in Python,
        # meaning equal elements retain their relative order from the input even with reverse=True.
        # Let's verify: Python's sorted() with reverse=True still uses stable sort, ties preserve original order.
        # Yes - documented behavior: sort is stable regardless of reverse.
        
        for idx, inv in inv_list_sorted:
            lines = inv["lines"]
            # compute volume per product (excluding credit lines)
            volumes = {}
            for line in lines:
                if line["quantity"] > 0:
                    volumes[line["product"]] = volumes.get(line["product"], 0) + line["quantity"]

            subtotal = 0
            tax_class_totals = {}

            for line in lines:
                qty = line["quantity"]
                price = line["unit_price"]
                gross = qty * price
                tax_class = line["tax_class"]

                if qty < 0:
                    # credit line - no volume discount
                    vol_disc = Decimal(0)
                else:
                    product = line["product"]
                    vol = volumes.get(product, 0)
                    disc_bps = get_tier_discount(vol)
                    vol_disc_exact = Decimal(gross) * Decimal(disc_bps) / Decimal(10000)
                    vol_disc = Decimal(round_half_even_cents(vol_disc_exact))

                after_vol = Decimal(gross) - vol_disc

                cust_disc_exact = after_vol * Decimal(own_discount) / Decimal(10000)
                cust_disc = Decimal(round_half_even_cents(cust_disc_exact))

                net = after_vol - cust_disc
                net_int = int(net)

                subtotal += net_int
                tax_class_totals[tax_class] = tax_class_totals.get(tax_class, 0) + net_int

            # check if invoice has only credit lines
            has_positive = any(line["quantity"] > 0 for line in lines)

            top_up = 0
            if has_positive and subtotal < min_amount:
                top_up = min_amount - subtotal

            net_total = subtotal + top_up

            if top_up > 0:
                tax_class_totals[min_tax_class] = tax_class_totals.get(min_tax_class, 0) + top_up

            # compute taxes
            taxes = []
            for tc in sorted(tax_class_totals.keys()):
                taxable = tax_class_totals[tc]
                rate = tax_rates[tc]
                tax_exact = Decimal(taxable) * Decimal(rate) / Decimal(10000)
                tax_val = round_half_up_abs(tax_exact)
                taxes.append([tc, tax_val])

            total = net_total + sum(t[1] for t in taxes)

            result.append({
                "id": inv["id"],
                "top_up": top_up,
                "net": net_total,
                "taxes": taxes,
                "total": total
            })

    return result
